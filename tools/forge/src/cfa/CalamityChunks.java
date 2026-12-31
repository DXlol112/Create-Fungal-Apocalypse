package cfa;

import com.Harbinger.Spore.Core.SConfig;
import com.Harbinger.Spore.Sentities.BaseEntities.Calamity;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.EntityLeaveLevelEvent;
import net.minecraftforge.eventbus.api.EventPriority;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** An unloaded boss can be outside view distance even at 300 blocks. Keep positions, never entities. */
public final class CalamityChunks extends SavedData {
    static final int RADIUS = 300;
    private static final TicketType<UUID> TICKET =
            TicketType.m_9465_("cfa_calamity", UUID::compareTo, 600);
    private final Map<UUID, Vec3> positions = new HashMap<>();
    private final Map<UUID, ChunkPos> active = new HashMap<>();
    private final List<Vec3> players = new ArrayList<>();

    static void register() {
        var bus = MinecraftForge.EVENT_BUS;
        bus.addListener(EventPriority.LOWEST, CalamityChunks::join);
        bus.addListener(CalamityChunks::leave);
        bus.addListener(CalamityChunks::tick);
    }

    public static boolean manages(Entity entity) {
        return entity instanceof Calamity;
    }

    private static CalamityChunks of(ServerLevel level) {
        return level.m_8895_().m_164861_(CalamityChunks::read, CalamityChunks::new, "cfa_calamities");
    }

    static String status(ServerLevel level) {
        var data = of(level);
        return ", calamities=" + data.positions.size() + ", activeCalamities=" + data.active.size();
    }

    private static CalamityChunks read(CompoundTag tag) {
        var data = new CalamityChunks();
        for (String id : tag.m_128431_()) {
            var pos = tag.m_128469_(id);
            data.positions.put(UUID.fromString(id), new Vec3(pos.m_128459_("x"), 0, pos.m_128459_("z")));
        }
        return data;
    }

    @Override public CompoundTag m_7176_(CompoundTag tag) {
        positions.forEach((id, pos) -> {
            var entry = new CompoundTag();
            entry.m_128347_("x", pos.f_82479_);
            entry.m_128347_("z", pos.f_82481_);
            tag.m_128365_(id.toString(), entry);
        });
        return tag;
    }

    // Read each chunk's saved entities once without loading the chunk into the world.
    public static void migrate(ServerLevel level, Map<ChunkPos, Set<UUID>> owners) {
        if (owners.isEmpty()) return;
        var data = of(level);
        var storage = Hibernation.entities(level);
        for (var entry : owners.entrySet()) {
            var saved = storage.m_156587_(entry.getKey()).join();
            if (saved.isEmpty()) continue;
            var entities = saved.get().m_128437_("Entities", 10);
            for (int i = 0; i < entities.size(); i++) {
                var entity = entities.m_128728_(i);
                if (!entity.m_128403_("UUID")) continue;
                UUID id = entity.m_128342_("UUID");
                if (!entry.getValue().contains(id)) continue;
                var pos = entity.m_128437_("Pos", 6);
                if (pos.size() == 3) data.remember(id, new Vec3(pos.m_128772_(0), 0, pos.m_128772_(2)));
            }
        }
    }

    private static boolean sameXZ(Vec3 a, Vec3 b) {
        return a.f_82479_ == b.f_82479_ && a.f_82481_ == b.f_82481_;
    }

    private void remember(UUID id, Vec3 pos) {
        var previous = positions.put(id, pos);
        if (previous == null || !sameXZ(previous, pos)) m_77762_();
    }

    private static void join(EntityJoinLevelEvent event) {
        var owner = event.getEntity();
        if (manages(owner) && event.getLevel() instanceof ServerLevel level)
            of(level).remember(owner.m_20148_(), owner.m_20182_());
    }

    private static void leave(EntityLeaveLevelEvent event) {
        var owner = event.getEntity();
        if (!manages(owner) || !(event.getLevel() instanceof ServerLevel level)) return;
        var data = of(level);
        UUID id = owner.m_20148_();
        // Forge also sends this event when an entity stops being tracked, before
        // the region is written. Its removal reason is still null in that case.
        var reason = owner.m_146911_();
        if (reason == null || reason == Entity.RemovalReason.UNLOADED_TO_CHUNK
                || reason == Entity.RemovalReason.UNLOADED_WITH_PLAYER)
            data.remember(id, owner.m_20182_());
        else if (data.positions.remove(id) != null) data.m_77762_();
        data.release(level, id);
    }

    private void release(ServerLevel level, UUID id) {
        var old = active.remove(id);
        if (old != null) level.m_7726_().m_8438_(TICKET, old, 2, id);
    }

    static void sleep(ServerLevel level) {
        var data = of(level);
        data.active.forEach((id, chunk) -> level.m_7726_().m_8438_(TICKET, chunk, 2, id));
        data.active.clear();
        data.players.clear();
    }

    private static void tick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        var server = event.getServer();
        boolean renew = server.m_129921_() % 100 == 0;
        boolean enabled = SConfig.SERVER.calamity_chunk.get();
        for (var level : server.m_129785_()) of(level).update(level, enabled, renew);
    }

    private boolean nearby(Vec3 pos) {
        for (int i = 0; i < players.size(); i++) {
            if (ProtoChunks.inRange(players.get(i), pos.f_82479_, pos.f_82481_, RADIUS)) return true;
        }
        return false;
    }

    private void updateTicket(ServerLevel level, UUID id, ChunkPos previous, ChunkPos chunk, boolean renew) {
        if (chunk == null) {
            if (previous != null) release(level, id);
            return;
        }
        if (!chunk.equals(previous)) {
            if (previous != null) release(level, id);
            active.put(id, chunk);
        } else if (!renew) return;
        level.m_7726_().m_8387_(TICKET, chunk, 2, id);
    }

    private void update(ServerLevel level, boolean enabled, boolean renew) {
        players.clear();
        if (positions.isEmpty()) return;
        // Snapshot eligible players once per dimension. Keep tracking bosses even with no players.
        if (enabled) {
            for (var player : level.m_6907_()) {
                if (ProtoChunks.eligible(player)) players.add(player.m_20182_());
            }
        }
        var iterator = positions.entrySet().iterator();
        while (iterator.hasNext()) {
            var entry = iterator.next();
            var id = entry.getKey();
            var pos = entry.getValue();
            var previous = active.get(id);
            var chunk = previous;
            var owner = level.m_8791_(id);
            if (owner instanceof Calamity && owner.m_6084_()) {
                chunk = owner.m_146902_();
                if (!sameXZ(pos, owner.m_20182_())) {
                    pos = owner.m_20182_();
                    entry.setValue(pos);
                    m_77762_();
                }
            } else if (previous != null && level.m_143319_(previous.m_45588_())
                    && !Hibernation.manager(level).m_157550_(id)) {
                release(level, id);
                iterator.remove();
                m_77762_();
                continue;
            }
            if (!nearby(pos)) {
                chunk = null;
            } else if (chunk == null) {
                // First ticket for an unloaded boss.
                chunk = new ChunkPos((int) Math.floor(pos.f_82479_) >> 4, (int) Math.floor(pos.f_82481_) >> 4);
            }
            updateTicket(level, id, previous, chunk, renew);
        }
    }
}
