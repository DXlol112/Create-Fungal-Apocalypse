package cfa;

import com.Harbinger.Spore.ExtremelySusThings.SporeSavedData;
import com.Harbinger.Spore.Sentities.Organoids.Proto;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.event.TickEvent;

import java.util.UUID;

/** Only the dedicated server replaces Spore's permanent Proto requests. */
public final class ProtoChunks {
    private static final int CHECK_TICKS = 100;
    private static final int EXPIRY_TICKS = 600;
    private static final TicketType<UUID> TICKET =
            TicketType.m_9465_("cfa_proto", UUID::compareTo, EXPIRY_TICKS);

    private ProtoChunks() {}

    static int radius(MinecraftServer server) {
        return server.m_6846_().m_184213_() * 16;
    }

    static boolean eligible(ServerPlayer player) {
        return !player.m_5833_() && player.m_6084_() && !(player instanceof FakePlayer);
    }

    static boolean inRange(Vec3 player, double x, double z, int radius) {
        double dx = player.f_82479_ - x;
        double dz = player.f_82481_ - z;
        return dx * dx + dz * dz <= radius * radius;
    }

    public static boolean nearby(ServerLevel level, double x, double z) {
        int radius = radius(level.m_7654_());
        for (var player : level.m_6907_()) {
            if (eligible(player) && inRange(player.m_20182_(), x, z, radius)) return true;
        }
        return false;
    }

    static void tick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        var server = event.getServer();
        if (server.m_129921_() % CHECK_TICKS != 0) return;
        // A discarded entity can miss Spore's leave callback during chunk loading.
        // Drop only removed instances, never a live replacement with the same UUID.
        var protos = SporeSavedData.getHiveminds();
        protos.removeIf(Proto::m_213877_);
        for (var proto : protos) {
            if (!(proto.m_9236_() instanceof ServerLevel level) || level.m_7654_() != server
                    || !proto.m_6084_() || level.m_8791_(proto.m_20148_()) != proto
                    || !proto.shouldLoadChunk() || !nearby(level, proto.m_20185_(), proto.m_20189_())) continue;
            // Same ticket strength as Spore. Minecraft expires it even if the owner stops ticking.
            level.m_7726_().m_8387_(TICKET, proto.m_146902_(), 2, proto.m_20148_());
        }
    }
}
