package cfa;

import com.Harbinger.Spore.Sentities.BasicInfected.InfectedHuman;
import com.simibubi.create.content.contraptions.AbstractContraptionEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.navigation.GroundPathNavigation;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.level.pathfinder.Node;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.common.ForgeConfigSpec;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.level.ChunkEvent;
import net.minecraftforge.event.level.LevelEvent;
import net.minecraftforge.event.server.ServerStoppedEvent;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.ForgeRegistries;
import org.valkyrienskies.mod.common.VSGameUtilsKt;

import java.util.*;
import java.util.concurrent.*;

/** Server-thread adapter. A field supplies Path nodes only after Spore has selected a target. */
public final class HordeNavigation {
    private static final ForgeConfigSpec SPEC;
    private static final ForgeConfigSpec.BooleanValue ENABLED, ASYNC, SWARM;
    private static final ForgeConfigSpec.IntValue MIN_REQUESTS, BUDGET, SWARM_SIZE;
    static {
        var builder = new ForgeConfigSpec.Builder().push("navigation");
        ENABLED = builder.define("enabled", true);
        ASYNC = builder.define("asyncFields", false);
        MIN_REQUESTS = builder.defineInRange("minimumRequests", 12, 2, 256);
        BUDGET = builder.defineInRange("buildBudgetMicros", 2000, 100, 5000);
        SWARM = builder.define("ignoreSwarmPush", true);
        SWARM_SIZE = builder.defineInRange("minimumSwarmSize", 4, 3, 32);
        SPEC = builder.pop().build();
    }

    private static final int MAX_GROUPS = 32;
    private static final Map<Key, Group> groups = new HashMap<>();
    private static final Map<Block, Boolean> floors = new IdentityHashMap<>();
    private static final Set<String> solid = Set.of("stone", "bedrock", "grass_block", "dirt", "coarse_dirt",
            "rooted_dirt", "cobblestone", "stone_bricks", "deepslate", "cobbled_deepslate", "andesite",
            "diorite", "granite", "gravel", "sand", "sandstone", "snow_block", "oak_planks", "spruce_planks");

    private static long remaining, requests, hits, built, retries, dynamic, fallback, nanos;
    private static boolean disabled;

    private record Key(ServerLevel level, UUID target, int y, int range, int reach) {}

    static void register(FMLJavaModLoadingContext context) {
        context.registerConfig(ModConfig.Type.SERVER, SPEC, "cfa-horde-navigation.toml");
        var bus = MinecraftForge.EVENT_BUS;
        bus.addListener(HordeNavigation::tick);
        bus.addListener(HordeNavigation::stop);
        bus.addListener(HordeNavigation::unload);
        bus.addListener(HordeNavigation::chunk);
        HordeTargetsGoal.register();
    }

    private static void stop(ServerStoppedEvent event) {
        groups.clear();
        floors.clear();
        FieldWorker.stop();
        CollisionCandidates.scans = 0;
        SwarmCollisions.begin(0);
        SwarmCollisions.skipped = SwarmCollisions.reused = 0;
        disabled = false;
        remaining = requests = hits = built = retries = dynamic = fallback = nanos = 0;
    }

    private static void tick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.START) return;
        SwarmCollisions.begin(enabled() && SWARM.get() ? SWARM_SIZE.get() : 0);
        if (!SPEC.isLoaded()) return;
        remaining = BUDGET.get() * 1000L;
        int now = event.getServer().m_129921_();
        if (!ENABLED.get()) groups.clear();
        else if (now % 20 == 0) groups.values().removeIf(g -> now - g.last > 40);
    }

    private static void unload(LevelEvent.Unload event) {
        if (event.getLevel() instanceof ServerLevel level) groups.keySet().removeIf(k -> k.level == level);
    }

    private static void chunk(ChunkEvent.Unload event) {
        if (!(event.getLevel() instanceof ServerLevel level) || !level.m_7654_().m_18695_()) return;
        var pos = event.getChunk().m_7697_();
        groups.values().removeIf(g -> g.key.level == level && g.near(pos.f_45578_ << 4, pos.f_45579_ << 4, 16));
    }

    public static void changed(Level world, BlockPos pos) {
        if (!(world instanceof ServerLevel level) || !level.m_7654_().m_18695_() || groups.isEmpty()) return;
        for (var group : groups.values()) {
            if (group.key.level == level && Math.abs(group.key.y - pos.m_123342_()) <= 2)
                group.invalidate(pos.m_123341_(), pos.m_123343_());
        }
    }

    static String status() {
        return "horde=" + enabled() + ", groups=" + groups.size()
                + ", requests=" + requests + ", shared=" + hits + ", fields=" + built + ", retriesSaved="
                + retries + ", movingAreas=" + dynamic + ", fallback=" + fallback + ", navMs=" + nanos / 1000000
                + ", candidateHits=" + HordeTargetsGoal.hits + ", staleFrames=" + ShipFrames.skipped()
                + ", sectionScans=" + CollisionCandidates.scans + ", swarmContactsSkipped=" + SwarmCollisions.skipped
                + ", swarmListsReused=" + SwarmCollisions.reused;
    }

    static boolean enabled() {
        return !disabled && SPEC.isLoaded() && ENABLED.get();
    }

    private static boolean safeFloor(Block block) {
        return floors.computeIfAbsent(block, b -> {
            var id = ForgeRegistries.BLOCKS.getKey(b);
            return id != null && id.m_135827_().equals("minecraft") && solid.contains(id.m_135815_());
        });
    }

    // Natural spawns have a fractional follow-range modifier. Share only the
    // search envelope. The individual range is still enforced on every path.
    static int envelope(double range) {
        // Center the common 16-block range in a bucket, so its random
        // positive and negative spawn bonuses share the same search.
        return Math.min(32, 2 + 4 * (int) Math.ceil((range - 2) / 4));
    }

    private static final class FieldWorker {
        private static ExecutorService pool;

        static Future<FlowField> submit(boolean[] walk, int width, int goal, int range) {
            if (pool == null) pool = new ThreadPoolExecutor(2, 2, 0, TimeUnit.SECONDS,
                    new ArrayBlockingQueue<>(MAX_GROUPS), action -> {
                        Thread worker = new Thread(action, "CFA flow field");
                        worker.setDaemon(true);
                        return worker;
                    });
            boolean[] snapshot = walk.clone();
            try {
                return pool.submit(() -> new FlowField(snapshot, width, goal, range));
            } catch (RejectedExecutionException full) {
                remaining = 0;
                return null;
            }
        }

        static void stop() {
            if (pool != null) pool.shutdownNow();
            pool = null;
        }
    }

    // One instance per PathFinder. Never share a mutable Path or its cursor between mobs.
    public static final class Request {
        private Group group;
        private int index, tick;
        private float pendingRange;

        public Path start(Mob mob, Set<BlockPos> targets, float range, int reach, float multiplier) {
            group = null;
            pendingRange = 0;
            if (disabled || !SPEC.isLoaded() || !ENABLED.get() || mob.getClass() != InfectedHuman.class
                    || targets.size() != 1 || reach < 0 || reach > 1 || range < 4 || range > 32 || !Float.isFinite(range)
                    || multiplier != 1 || mob.m_21573_().getClass() != GroundPathNavigation.class
                    || mob.m_20205_() != .6f || mob.m_20206_() != 1.9f || !mob.m_20096_()
                    || mob.m_20159_() || mob.m_20069_() || mob.m_20077_()
                    || !(mob.m_9236_() instanceof ServerLevel world) || !world.m_7654_().m_18695_()) return null;
            var target = mob.m_5448_();
            if (target == null || !target.m_6084_() || target.m_20159_() || target.m_9236_() != world) return null;
            BlockPos from = mob.m_20183_(), goal = target.m_20183_();
            if (!targets.contains(goal) || from.m_123342_() != goal.m_123342_() || from.equals(goal)
                    || from.m_123331_(goal) >= range * range) return null;
            long time = System.nanoTime();
            requests++;
            try {
                tick = world.m_7654_().m_129921_();
                var key = new Key(world, target.m_20148_(), goal.m_123342_(), envelope(range), reach);
                group = groups.get(key);
                if (group == null) {
                    if (groups.size() >= MAX_GROUPS || remaining <= 0) return null;
                    groups.put(key, group = new Group(key, goal, tick));
                }
                if (!group.ready(goal, tick)) return null;
                index = group.index(from.m_123341_(), from.m_123343_());
                if (index < 0 || !group.walk[index]) return null;
                var path = group.route(index, tick, range);
                // Only identical ranges can safely reuse a partial vanilla search.
                if (path == null) pendingRange = range;
                if (path == null) fallback++;
                else hits++;
                return path;
            } catch (RuntimeException | LinkageError error) {
                disabled = true;
                groups.clear();
                com.mojang.logging.LogUtils.getLogger().error("CFA navigation disabled, using original paths", error);
                return null;
            } finally {
                if (pendingRange == 0) group = null;
                nanos += System.nanoTime() - time;
            }
        }

        public void finish(Path path) {
            if (pendingRange != 0 && path != null && !path.m_77403_() && path.getClass() == Path.class)
                group.remember(index, tick, pendingRange, path);
            group = null;
            pendingRange = 0;
        }
    }

    private record Failure(int until, int delay, float range, int[] path) {}

    private static final class Group {
        final Key key;
        final int width, radius;
        final boolean[] walk;
        final int[] traffic;
        final BitSet dirty;
        final Map<Integer, Failure> failures = new HashMap<>();
        int x0, z0, last, window, count, checked = -1;
        boolean moving;
        BlockPos target;
        FlowField field;
        Future<FlowField> future;

        Group(Key key, BlockPos goal, int tick) {
            this.key = key;
            radius = key.range + 5;
            width = radius * 2 + 1;
            walk = new boolean[width * width];
            traffic = new int[walk.length];
            dirty = new BitSet(walk.length);
            window = tick;
            center(goal);
        }

        void center(BlockPos goal) {
            x0 = goal.m_123341_() - radius;
            z0 = goal.m_123343_() - radius;
            dirty.set(0, walk.length);
            checked = -1;
            reset();
        }

        void reset() {
            if (future != null) future.cancel(false);
            future = null;
            field = null;
            failures.clear();
        }

        boolean near(int x, int z, int pad) {
            return x >= x0 - pad && x < x0 + width + pad && z >= z0 - pad && z < z0 + width + pad;
        }

        int index(int x, int z) {
            return near(x, z, 0) ? (z - z0) * width + x - x0 : -1;
        }

        void invalidate(int x, int z) {
            int p = index(x, z);
            if (p < 0) {
                if (near(x, z, key.range)) failures.clear();
                return;
            }
            dirty.set(p);
            reset();
        }

        boolean ready(BlockPos goal, int tick) {
            last = tick;
            if (tick - window >= 10) {
                window = tick;
                count = Math.min(count / 2, MIN_REQUESTS.get());
            }
            if (++count < MIN_REQUESTS.get()) return false;
            if (!near(goal.m_123341_(), goal.m_123343_(), -key.range - 1)) center(goal);
            if (!goal.equals(target)) {
                target = goal.m_7949_();
                reset();
            }
            if (checked != tick) {
                checked = tick;
                Arrays.fill(traffic, 0);
                var area = new AABB(x0 - 2, key.y - 3, z0 - 2, x0 + width + 2, key.y + 4, z0 + width + 2);
                moving = VSGameUtilsKt.isBlockInShipyard(key.level, goal)
                        || VSGameUtilsKt.getShipsIntersecting(key.level, area).iterator().hasNext()
                        || !key.level.m_45976_(AbstractContraptionEntity.class, area).isEmpty();
                if (moving) {
                    dynamic++;
                    reset();
                }
            }
            if (moving) return false;
            if (field != null) return true;
            if (future != null) {
                if (!future.isDone()) return false;
                try {
                    field = future.get();
                    future = null;
                    return true;
                } catch (InterruptedException interrupted) {
                    Thread.currentThread().interrupt();
                    return false;
                } catch (ExecutionException failed) {
                    throw new IllegalStateException(failed);
                }
            }
            if (remaining <= 0) return false;
            long start = System.nanoTime();
            try {
                refresh();
                int end = index(goal.m_123341_(), goal.m_123343_());
                if (!walk[end]) return false;
                built++;
                if (ASYNC.get()) {
                    future = FieldWorker.submit(walk, width, end, key.range);
                    return false;
                }
                field = new FlowField(walk, width, end, key.range);
                return true;
            } finally {
                remaining -= System.nanoTime() - start;
            }
        }

        void refresh() {
            var pos = new BlockPos.MutableBlockPos();
            var level = key.level;
            for (int p = dirty.nextSetBit(0); p >= 0; p = dirty.nextSetBit(p + 1)) {
                int x = p % width, z = p / width;
                walk[p] = false;
                if (x == 0 || x == width - 1 || z == 0 || z == width - 1) continue;
                pos.m_122178_(x + x0, key.y, z + z0);
                if (!level.m_46805_(pos) || !level.m_8055_(pos).m_60795_()) continue;
                pos.m_122178_(x + x0, key.y + 1, z + z0);
                if (!level.m_8055_(pos).m_60795_()) continue;
                pos.m_122178_(x + x0, key.y - 1, z + z0);
                walk[p] = safeFloor(level.m_8055_(pos).m_60734_());
            }
            dirty.clear();
        }

        Node node(int p) {
            var node = new Node(p % width + x0, key.y, p / width + z0);
            node.f_77282_ = BlockPathTypes.WALKABLE;
            return node;
        }

        Path route(int p, int tick, float range) {
            int cost = field.cost(p);
            if (cost < 0) {
                var old = failures.get(p);
                if (old == null || old.range != range || tick >= old.until) return null;
                var nodes = new ArrayList<Node>(old.path.length);
                for (int at : old.path) nodes.add(node(at));
                retries++;
                return new Path(nodes, target, false);
            }
            if (cost >= range * 10) return null;
            double distance = 0;
            var nodes = new ArrayList<Node>(1 + cost / 10);
            nodes.add(node(p));
            // Vanilla measures reach in Manhattan distance. A diagonal costs 14 and
            // must still advance even with the usual one-block pursuit tolerance.
            while (field.cost(p) > key.reach * 10) {
                int next = field.step(p, traffic);
                distance += field.cost(p) - field.cost(next) == 14 ? Math.sqrt(2) : 1;
                if (distance >= range) return null;
                p = next;
                traffic[p]++;
                nodes.add(node(p));
            }
            return new Path(nodes, target, true);
        }

        // Cache only an actual partial result, never invent a failure or cancel a goal.
        void remember(int index, int tick, float range, Path path) {
            if (field == null || field.cost(index) >= 0 || !target.equals(path.m_77406_())
                    || path.m_77398_() == 0 || path.m_77398_() > key.range + 1) return;
            int[] partial = new int[path.m_77398_()];
            for (int i = 0; i < partial.length; i++) {
                var n = path.m_77375_(i);
                int p = index(n.f_77271_, n.f_77273_);
                if (p < 0 || !walk[p] || n.f_77272_ != key.y || n.f_77282_ != BlockPathTypes.WALKABLE) return;
                partial[i] = p;
            }
            if (partial[0] != index) return;
            var previous = failures.get(index);
            int delay = previous == null || previous.range != range ? 5 : Math.min(40, previous.delay * 2);
            failures.put(index, new Failure(tick + delay, delay, range, partial));
        }
    }
}
