package cfa.mixin;

import cfa.Hibernation;
import it.unimi.dsi.fastutil.longs.Long2ObjectOpenHashMap;
import net.minecraft.network.protocol.status.ServerStatus;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.*;
import net.minecraft.util.SortedArraySet;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.chunk.storage.EntityStorage;
import net.minecraft.world.level.chunk.storage.IOWorker;
import net.minecraft.world.level.entity.EntityPersistentStorage;
import net.minecraft.world.level.entity.PersistentEntitySectionManager;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.Set;
import java.util.function.BooleanSupplier;

@Mixin(value = MinecraftServer.class, remap = false)
abstract class IdleServer {
    @Shadow private ServerStatus f_129757_;
    @Shadow protected abstract ServerStatus m_271988_();
    @Shadow protected abstract void resetStatusCache(ServerStatus status);
    @Unique private boolean cfa$wasIdle;

    // Skip the entire tick, including paired physics hooks from Valkyrien Skies.
    @Redirect(method = "m_130011_", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/server/MinecraftServer;m_5705_(Ljava/util/function/BooleanSupplier;)V"))
    private void cfa$idle(MinecraftServer instance, BooleanSupplier time) {
        boolean idle = instance instanceof DedicatedServer server && Hibernation.idle(server);
        if (idle != cfa$wasIdle) {
            cfa$wasIdle = idle;
            f_129757_ = m_271988_();
            resetStatusCache(f_129757_);
        }
        if (!idle) instance.m_5705_(time);
    }
}

@Mixin(value = ServerChunkCache.class, remap = false)
abstract class ChunkCacheAccess implements Hibernation.Cache {
    @Shadow @Final private DistanceManager f_8327_;
    public DistanceManager cfa$distance() { return f_8327_; }
}

@Mixin(value = ServerLevel.class, remap = false)
abstract class LevelEntities implements Hibernation.LevelAccess {
    @Shadow @Final private PersistentEntitySectionManager<Entity> f_143244_;
    public PersistentEntitySectionManager<Entity> cfa$manager() { return f_143244_; }
}

@Mixin(value = PersistentEntitySectionManager.class, remap = false)
abstract class EntityStorageAccess implements Hibernation.StorageAccess {
    @Shadow @Final private EntityPersistentStorage<?> f_157493_;
    public EntityPersistentStorage<?> cfa$storage() { return f_157493_; }
}

@Mixin(value = EntityStorage.class, remap = false)
abstract class EntityWorkerAccess implements Hibernation.WorkerAccess {
    @Shadow @Final private IOWorker f_156539_;
    public IOWorker cfa$worker() { return f_156539_; }
}

@Mixin(value = DistanceManager.class, remap = false)
abstract class IdleTickets implements Hibernation.Tickets {
    @Shadow @Final private Long2ObjectOpenHashMap<SortedArraySet<Ticket<?>>> f_140761_;
    @Shadow @Final private TickingTracker f_183901_;
    @Shadow abstract void m_140818_(long key, Ticket<?> ticket);
    @Shadow abstract void m_140784_(long key, Ticket<?> ticket);
    @Unique private final Long2ObjectOpenHashMap<Set<Ticket<?>>> cfa$parked = new Long2ObjectOpenHashMap<>();

    // A console command or a mod may revoke a parked ticket while the world sleeps.
    @Inject(method = "m_140818_", at = @At("HEAD"))
    private void cfa$forget(long key, Ticket<?> ticket, CallbackInfo ci) {
        if (cfa$parked.isEmpty()) return;
        var saved = cfa$parked.get(key);
        if (saved != null && saved.remove(ticket) && saved.isEmpty()) cfa$parked.remove(key);
    }

    public void cfa$suspend() {
        if (f_140761_.isEmpty()) return;
        // Removing a ticket can also remove its chunk key. Reuse one buffer for all chunks.
        var pending = new ArrayList<Ticket<?>>();
        for (long key : f_140761_.keySet().toLongArray()) {
            pending.clear();
            for (var ticket : f_140761_.get(key)) {
                var type = ticket.m_9428_();
                // Let vanilla finish lighting and release its own view-distance tickets.
                if (type != TicketType.f_9444_ && type != TicketType.f_9446_) pending.add(ticket);
            }
            for (var ticket : pending) {
                m_140818_(key, ticket);
                if (ticket.m_9428_().m_9469_() == 0) {
                    // Suspend only the loading graph. Preserve the existing ticking policy
                    // and Forge forceTicks flag for persistent loaders when the server wakes.
                    cfa$parked.computeIfAbsent(key, k -> new HashSet<>()).add(ticket);
                } else {
                    f_183901_.m_184165_(key, ticket);
                }
            }
        }
    }

    public void cfa$resume() {
        cfa$parked.forEach((key, tickets) -> {
            for (var ticket : tickets) m_140784_(key, ticket);
        });
        cfa$parked.clear();
    }
}
