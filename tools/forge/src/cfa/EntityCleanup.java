package cfa;

import com.Harbinger.Spore.Core.SConfig;
import com.Harbinger.Spore.Core.Sblocks;
import com.Harbinger.Spore.ExtremelySusThings.ChunkLoaderHelper;
import com.Harbinger.Spore.Sentities.BaseEntities.Infected;
import com.Harbinger.Spore.Sentities.BasicInfected.InfectedHuman;
import it.unimi.dsi.fastutil.longs.Long2LongOpenHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.fml.ModList;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.common.ForgeConfigSpec;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.level.BlockEvent;
import net.minecraftforge.event.server.ServerStoppedEvent;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

import java.util.*;

public final class EntityCleanup {
    private static final ForgeConfigSpec SPEC;
    private static final ForgeConfigSpec.BooleanValue ENABLED, ADAPTIVE, REMAINS, MONITOR;
    private static final ForgeConfigSpec.IntValue THRESHOLD, SHARE;
    private static final ForgeConfigSpec.IntValue INTERVAL, RADIUS, SAFE, BATCH, NORMAL, MINIMUM;
    private static final ForgeConfigSpec.IntValue AGE, REMAINS_LIMIT, REMAINS_BATCH, REMAINS_SAFE;
    static {
        var builder = new ForgeConfigSpec.Builder();
        builder.push("cleanup");
        ENABLED = builder.define("enabled", true);
        ADAPTIVE = builder.define("adaptiveMode", true);
        MONITOR = builder.define("monitorOnly", false);
        THRESHOLD = builder.defineInRange("emergencyMspt", 65, 50, 500);
        SHARE = builder.defineInRange("minimumIdlePercent", 30, 10, 100);
        INTERVAL = builder.defineInRange("checkIntervalTicks", 100, 20, 1200);
        RADIUS = builder.defineInRange("cleanupRadius", 64, 16, 128);
        SAFE = builder.defineInRange("protectedRadius", 24, 0, 128);
        BATCH = builder.defineInRange("maxRemovalsPerCheck", 5, 1, 20);
        builder.pop().push("limits");
        NORMAL = builder.defineInRange("normalMobLimit", 60, 1, 10000);
        MINIMUM = builder.defineInRange("minimumMobLimit", 30, 1, 10000);
        builder.pop().push("remains");
        REMAINS = builder.define("enabled", false);
        AGE = builder.defineInRange("minimumAgeMinutes", 30, 1, 1440);
        REMAINS_LIMIT = builder.defineInRange("limit", 50, 1, 4096);
        REMAINS_BATCH = builder.defineInRange("maxRemovalsPerCheck", 3, 1, 20);
        REMAINS_SAFE = builder.defineInRange("protectedRadius", 16, 0, 128);
        SPEC = builder.pop().build();
    }

    private record Candidate(Infected mob, double distance) {}
    private record Remains(Block block, long placed) {}
    private static final Map<ServerLevel, LinkedHashMap<BlockPos, Remains>> remains = new HashMap<>();
    private static int cursor, overload, removed, cleared;
    private static final Map<ServerLevel, Long2LongOpenHashMap> costs = new IdentityHashMap<>();
    private static Map<UUID, Integer> pressure = new HashMap<>();
    private static double localCost;
    private static int measured;
    private static boolean sampling;

    public static boolean sampling() {
        return sampling;
    }

    // Attribute CPU pressure locally. Cap a single sample to exclude GC pauses and chunk IO spikes.
    public static void recordTick(InfectedHuman mob, long nanos) {
        if (mob.m_5448_() != null || !(mob.m_9236_() instanceof ServerLevel level)) return;
        var pos = mob.m_20183_();
        long key = ((long) (pos.m_123341_() >> 4) << 32) | ((pos.m_123343_() >> 4) & 0xffffffffL);
        costs.computeIfAbsent(level, ignored -> new Long2LongOpenHashMap()).addTo(key, Math.min(nanos, 250000L));
    }

    private static double nearbyCost(ServerPlayer player) {
        var samples = costs.get(player.m_9236_());
        if (samples == null) return 0;
        long total = 0;
        for (var entry : samples.long2LongEntrySet()) {
            double dx = (entry.getLongKey() >> 32) * 16 + 8 - player.m_20185_();
            double dz = (int) entry.getLongKey() * 16 + 8 - player.m_20189_();
            if (dx * dx + dz * dz <= RADIUS.get() * RADIUS.get()) total += entry.getLongValue();
        }
        return total / (Math.max(1, measured) * 1e6);
    }

    static void register(FMLJavaModLoadingContext context) {
        context.registerConfig(ModConfig.Type.SERVER, SPEC, "cfa-entity-cleanup.toml");
        MinecraftForge.EVENT_BUS.addListener(EntityCleanup::tick);
        MinecraftForge.EVENT_BUS.addListener(EntityCleanup::placed);
        MinecraftForge.EVENT_BUS.addListener(EntityCleanup::broken);
        MinecraftForge.EVENT_BUS.addListener(EntityCleanup::stop);
        MinecraftForge.EVENT_BUS.addListener(EntityCleanup::commands);
        if (ModList.get().isLoaded("chunky")) Pregeneration.register();
    }

    private static void commands(RegisterCommandsEvent event) {
        var root = Commands.m_82127_("cfa").requires(source -> source.m_6761_(2));
        if (ModList.get().isLoaded("chunky")) root.then(Pregeneration.commands());
        root.then(Commands.m_82127_("performance").then(Commands.m_82127_("chunks").executes(context -> {
            var source = context.getSource();
            var server = source.m_81377_();
            var requests = ChunkLoaderHelper.ACTIVE_REQUESTS.values();
            source.m_288197_(() -> Component.m_237113_("CFA MSPT=" + server.m_129903_() + ", "
                    + status() + ", Spore requests=" + requests.size()
                    + (server.m_6982_() ? ", protoRadius=" + ProtoChunks.radius(server)
                            + ", calamityRadius=" + CalamityChunks.RADIUS + ", " + Hibernation.status() : "")
                    + ", " + InfectionTable.status()
                    + ", " + HordeNavigation.status()), false);
            for (var level : server.m_129785_()) {
                var name = level.m_46472_().m_135782_();
                source.m_288197_(() -> Component.m_237113_(name + " loaded=" + level.m_7726_().m_8482_()
                        + ", vanilla forced=" + level.m_8902_().size()
                        + (server.m_6982_() ? CalamityChunks.status(level) : "")), false);
                for (var request : requests) {
                    if (request.getDimension() != level) continue;
                    var id = request.getOwnerUUID();
                    var owner = id == null ? null : level.m_8791_(id);
                    source.m_288197_(() -> Component.m_237113_("  " + request.getRequestID() + " owner=" + id
                            + " " + (owner == null ? "unloaded/unknown" : owner.m_20078_())
                            + ", chunks=" + request.getChunkPositionsToLoad().length
                            + ", ticks=" + request.getTicksUntilExpiration()), false);
                }
            }
            return 1;
        })));
        event.getDispatcher().register(root);
    }

    public static boolean enabled() {
        return SPEC.isLoaded() && ENABLED.get() && !SConfig.SERVER.dissableDespawnSystem.get();
    }

    private static void stop(ServerStoppedEvent event) {
        InfectionTable.reset();
        remains.clear();
        costs.clear();
        pressure.clear();
        measured = 0;
        sampling = false;
        localCost = 0;
        cursor = overload = removed = cleared = 0;
    }

    static String status() {
        return "cleanup=" + enabled() + ", monitor=" + (SPEC.isLoaded() && MONITOR.get())
                + ", idleMs=" + localCost + ", overload=" + overload + ", discarded=" + removed
                + ", remains=" + remains.values().stream().mapToInt(Map::size).sum() + ", cleared=" + cleared;
    }

    private static void tick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !SPEC.isLoaded()) return;
        InfectionTable.endTick();
        var server = event.getServer();
        int tick = server.m_129921_();
        var players = server.m_6846_().m_11314_();
        measured++;
        float mspt = server.m_129903_();
        sampling = !players.isEmpty() && enabled() && ADAPTIVE.get() && mspt >= 50;
        if (players.isEmpty() || !enabled()) {
            costs.clear();
            pressure.clear();
            measured = 0;
            overload = 0;
            if (players.isEmpty()) return;
        }
        boolean checkMobs = enabled() && tick % INTERVAL.get() == 0;
        boolean checkRemains = tick % 600 == 0 && REMAINS.get() && !MONITOR.get();
        if (!checkMobs && !checkRemains) return;
        boolean busy = ModList.get().isLoaded("chunky") && Pregeneration.busy();
        if (checkRemains && !busy) clearRemains(players.get((tick / 600) % players.size()));
        if (!checkMobs) return;

        cursor = (cursor + 1) % players.size();
        var selected = players.get(cursor);
        var next = new HashMap<UUID, Integer>();
        boolean overloaded = !busy && ADAPTIVE.get() && measured >= INTERVAL.get() && mspt > THRESHOLD.get();
        for (var player : players) {
            double cost = nearbyCost(player);
            if (player == selected) localCost = cost;
            if (overloaded && !player.m_5833_() && cost * 100 >= mspt * SHARE.get()) {
                var id = player.m_20148_();
                next.put(id, Math.min(3, pressure.getOrDefault(id, 0) + 1));
            }
        }
        pressure = next;
        overload = pressure.getOrDefault(selected.m_20148_(), 0);
        costs.clear();
        measured = 0;
        if (MONITOR.get() || busy || (ADAPTIVE.get() && overload < 3)) return;
        int normal = NORMAL.get();
        int minimum = Math.min(normal, MINIMUM.get());
        double load = ADAPTIVE.get() ? Math.min(1, (mspt - THRESHOLD.get()) / 30) : 0;
        int limit = normal - (int) (load * (normal - minimum));
        int batch = ADAPTIVE.get() ? 1 + (int) (load * (BATCH.get() - 1)) : BATCH.get();
        // One region and one shared removal budget per interval, including overlapping players.
        clean(selected, limit, batch);
    }

    private static boolean eligible(Infected mob) {
        // Only ordinary Spore variants are eligible. Unknown types fail closed.
        return mob.getClass() == InfectedHuman.class
                && !mob.m_20088_().m_135370_(Infected.PERSISTENT) && !mob.getLinked()
                && mob.getSearchPos() == null && mob.getFollowPartner() == null && mob.m_21573_().m_26571_()
                && mob.m_6084_() && !mob.m_8077_() && !mob.m_21532_() && !mob.m_21523_()
                && !mob.m_21525_() && !mob.m_20159_() && !mob.m_20160_() && mob.m_19880_().isEmpty()
                && mob.m_5448_() == null && mob.f_19797_ > 200
                && mob.f_19797_ - Math.max(mob.m_21213_(), mob.m_21215_()) > 200
                && mob.getKills() == 0 && mob.getEvoPoints() == 0
                && !SConfig.SERVER.despawn_blacklist.get().contains(mob.m_20078_());
    }

    private static void clean(ServerPlayer player, int limit, int batch) {
        if (player.m_5833_()) return;
        ServerLevel level = (ServerLevel) player.m_9236_();
        int radius = RADIUS.get(), safe = SAFE.get();
        var nearby = level.m_6443_(Infected.class, player.m_20191_().m_82400_(radius),
                mob -> mob.m_20280_(player) <= radius * radius && eligible(mob));
        if (nearby.size() <= limit) return;
        int count = Math.min(nearby.size() - limit, batch);
        var farthest = new PriorityQueue<Candidate>(Comparator.comparingDouble(Candidate::distance));
        for (var mob : nearby) {
            double nearest = Double.MAX_VALUE;
            for (var other : level.m_6907_()) nearest = Math.min(nearest, mob.m_20280_(other));
            if (nearest <= safe * safe) continue;
            farthest.offer(new Candidate(mob, nearest));
            if (farthest.size() > count) farthest.poll();
        }
        for (var candidate : farthest) {
            candidate.mob.m_146870_();
            removed++;
        }
    }

    // Only track direct drops from Infected.placeRemains. No world scan or chunk loading.
    public static void record(Level level, BlockPos pos, BlockState state) {
        if (!(level instanceof ServerLevel server) || !SPEC.isLoaded() || !REMAINS.get()) return;
        // The same Spore method can also plant live growths.
        if (state.m_60734_() != Sblocks.REMAINS.get() && state.m_60734_() != Sblocks.WALL_REMAINS.get()) return;
        var entries = remains.computeIfAbsent(server, key -> new LinkedHashMap<>());
        entries.remove(pos);
        if (entries.size() >= 4096) entries.remove(entries.keySet().iterator().next());
        entries.put(pos.m_7949_(), new Remains(state.m_60734_(), level.m_46467_()));
    }

    private static void placed(BlockEvent.EntityPlaceEvent event) {
        var entries = remains.get(event.getLevel());
        if (entries != null) entries.remove(event.getPos());
    }

    private static void broken(BlockEvent.BreakEvent event) {
        var entries = remains.get(event.getLevel());
        if (entries != null) entries.remove(event.getPos());
    }

    private static void clearRemains(ServerPlayer player) {
        ServerLevel level = (ServerLevel) player.m_9236_();
        var entries = remains.get(level);
        if (entries == null || player.m_5833_()) return;
        int total = 0, radius = RADIUS.get(), safe = REMAINS_SAFE.get();
        var candidates = new ArrayList<BlockPos>();
        var iterator = entries.entrySet().iterator();
        while (iterator.hasNext()) {
            var entry = iterator.next();
            var pos = entry.getKey();
            if (!level.m_46805_(pos)) {
                iterator.remove();
                continue;
            }
            if (pos.m_123331_(player.m_20183_()) > radius * radius) continue;
            var state = level.m_8055_(pos);
            if (state.m_60734_() != entry.getValue().block) {
                iterator.remove();
                continue;
            }
            total++;
            if (candidates.size() >= REMAINS_BATCH.get()
                    || level.m_46467_() - entry.getValue().placed < AGE.get() * 1200L
                    || SporeCombat.protects("spore_breaking", state)
                    || level.m_6907_().stream().anyMatch(p -> pos.m_123331_(p.m_20183_()) <= safe * safe)
                    || !level.m_45976_(Infected.class, new AABB(pos).m_82400_(8)).isEmpty()) continue;
            candidates.add(pos);
        }
        for (var pos : candidates) {
            if (total <= REMAINS_LIMIT.get()) break;
            var old = entries.remove(pos);
            if (old != null && level.m_8055_(pos).m_60734_() == old.block && level.m_7471_(pos, false)) {
                total--;
                cleared++;
            }
        }
    }
}
