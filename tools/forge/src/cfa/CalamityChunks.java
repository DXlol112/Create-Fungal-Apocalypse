package cfa;

import com.Harbinger.Spore.Core.SConfig;
import com.Harbinger.Spore.ExtremelySusThings.ChunkLoadRequest;
import com.Harbinger.Spore.Sentities.BaseEntities.Calamity;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.EntityLeaveLevelEvent;
import net.minecraftforge.eventbus.api.EventPriority;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** An unloaded boss can be outside view distance even at 300 blocks. Keep positions, never entities. */
public final class CalamityChunks extends SavedData {
    static final int RADIUS = 300;
    private static final TicketType<UUID> TICKET =
            TicketType.m_9465_("cfa_calamity", UUID::compareTo, 600);
    private record Position(double x, double z) {
        ChunkPos chunk() {
            return new ChunkPos((int) Math.floor(x) >> 4, (int) Math.floor(z) >> 4);
        }
    }

    private final Map<UUID, Position> positions = new HashMap<>();
    private final Map<UUID, ChunkPos> active = new HashMap<>();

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
            data.positions.put(UUID.fromString(id), new Position(pos.m_128459_("x"), pos.m_128459_("z")));
        }
        return data;
    }

    @Override public CompoundTag m_7176_(CompoundTag tag) {
        positions.forEach((id, pos) -> {
            var entry = new CompoundTag();
            entry.m_128347_("x", pos.x);
            entry.m_128347_("z", pos.z);
            tag.m_128365_(id.toString(), entry);
        });
        return tag;
    }

    // Read only the saved entity NBT during migration. Never force a chunk to look up its owner.
    public static boolean migrate(ServerLevel level, ChunkLoadRequest request) {
        if (!request.getRequestID().startsWith("calamity_") || request.getDimension() != level) return false;
        UUID id = request.getOwnerUUID();
        if (id == null) return true;
        var data = of(level);
        for (var chunk : request.getChunkPositionsToLoad()) {
            var saved = Hibernation.entities(level).m_156587_(chunk).join();
            if (saved.isEmpty()) continue;
            var entities = saved.get().m_128437_("Entities", 10);
            for (int i = 0; i < entities.size(); i++) {
                var entity = entities.m_128728_(i);
                if (!entity.m_128403_("UUID") || !id.equals(entity.m_128342_("UUID"))) continue;
                var pos = entity.m_128437_("Pos", 6);
                if (pos.size() == 3) data.remember(id, new Position(pos.m_128772_(0), pos.m_128772_(2)));
            }
        }
        return true;
    }

    private void remember(UUID id, Position pos) {
        if (!pos.equals(positions.put(id, pos))) m_77762_();
    }

    private static void join(EntityJoinLevelEvent event) {
        var owner = event.getEntity();
        if (manages(owner) && event.getLevel() instanceof ServerLevel level)
            of(level).remember(owner.m_20148_(), new Position(owner.m_20185_(), owner.m_20189_()));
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
            data.remember(id, new Position(owner.m_20185_(), owner.m_20189_()));
        else if (data.positions.remove(id) != null) data.m_77762_();
        data.release(level, id);
    }

    private void release(ServerLevel level, UUID id) {
        var old = active.remove(id);
        if (old != null) level.m_7726_().m_8438_(TICKET, old, 2, id);
    }

    static void sleep(ServerLevel level) {
        var data = of(level);
        for (var id : java.util.List.copyOf(data.active.keySet())) data.release(level, id);
    }

    private static void tick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        var server = event.getServer();
        for (var level : server.m_129785_()) of(level).update(level, server.m_129921_() % 100 == 0);
    }

    private void update(ServerLevel level, boolean renew) {
        var iterator = positions.entrySet().iterator();
        while (iterator.hasNext()) {
            var entry = iterator.next();
            var id = entry.getKey();
            var owner = level.m_8791_(id);
            if (owner instanceof Calamity && owner.m_6084_()) {
                var current = new Position(owner.m_20185_(), owner.m_20189_());
                if (!current.equals(entry.getValue())) {
                    entry.setValue(current);
                    m_77762_();
                }
            } else if (active.containsKey(id) && level.m_143319_(entry.getValue().chunk().m_45588_())
                    && !Hibernation.manager(level).m_157550_(id)) {
                release(level, id);
                iterator.remove();
                m_77762_();
                continue;
            }
            var pos = entry.getValue();
            if (!SConfig.SERVER.calamity_chunk.get() || !ProtoChunks.nearby(level, pos.x, pos.z, RADIUS)) {
                release(level, id);
                continue;
            }
            var chunk = pos.chunk();
            if (!chunk.equals(active.get(id))) {
                release(level, id);
                active.put(id, chunk);
            } else if (!renew) continue;
            level.m_7726_().m_8387_(TICKET, chunk, 2, id);
        }
    }
}
