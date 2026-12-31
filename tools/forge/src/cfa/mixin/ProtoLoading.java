package cfa.mixin;

import cfa.ProtoChunks;
import cfa.CalamityChunks;
import com.Harbinger.Spore.ExtremelySusThings.ChunkLoadRequest;
import com.Harbinger.Spore.ExtremelySusThings.ChunkLoaderHelper;
import com.Harbinger.Spore.ExtremelySusThings.SporeSavedData;
import com.Harbinger.Spore.SBlockEntities.OutpostWatcherBlockEntity;
import com.Harbinger.Spore.Sentities.Organoids.Proto;
import com.Harbinger.Spore.sEvents.HandlerEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraftforge.event.level.LevelEvent;
import net.minecraftforge.event.entity.EntityEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.ArrayList;
import java.util.Collection;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.Set;
import java.util.UUID;

@Mixin(value = Proto.class, remap = false)
abstract class ProtoLoading {
    @Inject(method = "loadChunks", at = @At("HEAD"), cancellable = true)
    private void cfa$useTemporaryTicket(CallbackInfo ci) {
        ci.cancel();
    }
}

@Mixin(value = OutpostWatcherBlockEntity.class, remap = false)
abstract class OutpostSummons {
    // Spore only checks whether the dimension has players. Another loader can
    // keep the watcher ticking while its target is outside entity simulation.
    @Inject(method = "SummonOrganoids", at = @At("HEAD"), cancellable = true)
    private void cfa$checkTargetRange(ServerLevel level, double x, double y, double z,
                                      boolean variant, BlockPos watcher, CallbackInfo ci) {
        if (!ProtoChunks.nearby(level, x, z)) ci.cancel();
    }
}

@Mixin(value = ChunkLoaderHelper.class, remap = false)
abstract class SharedSporeTickets {
    // Spore uses the chunk position as its ticket key. removeRequest has already
    // removed its own entry when it asks to release the shared ticket.
    @Inject(method = "unforceChunk", at = @At("HEAD"), cancellable = true)
    private static void cfa$keepSharedTicket(ServerLevel level, ChunkPos pos, CallbackInfo ci) {
        for (var request : ChunkLoaderHelper.ACTIVE_REQUESTS.values()) {
            if (request.getDimension() == level && request.doesContainChunk(pos)) {
                ci.cancel();
                return;
            }
        }
    }
}

@Mixin(value = HandlerEvents.class, remap = false)
abstract class ProtoSavedRequests {
    @Inject(method = "LoadCalamity", at = @At("HEAD"), cancellable = true)
    private static void cfa$replaceSectionTickets(EntityEvent.EnteringSection event, CallbackInfo ci) {
        if (event.getEntity() instanceof Proto || CalamityChunks.manages(event.getEntity())) ci.cancel();
    }

    // Spore 2.2.0j restores saved requests before their owners are loaded.
    @Redirect(method = "onWorldLoad", at = @At(value = "INVOKE",
            target = "Lcom/Harbinger/Spore/ExtremelySusThings/SporeSavedData;getRequests()Ljava/util/Collection;"))
    private static Collection<ChunkLoadRequest> cfa$restoreLevelRequests(SporeSavedData data, LevelEvent.Load event) {
        var level = (ServerLevel) event.getLevel();
        var restore = new ArrayList<ChunkLoadRequest>();
        var owners = new LinkedHashMap<ChunkPos, Set<UUID>>();
        // Spore shares one static map across levels. Only restore tickets for this dimension.
        var requests = data.getRequests();
        var iterator = requests.iterator();
        int before = requests.size();
        while (iterator.hasNext()) {
            var request = iterator.next();
            if (request.getRequestID().startsWith("hivemind_")) {
                iterator.remove();
                continue;
            }
            if (request.getDimension() != level) continue;
            if (!request.getRequestID().startsWith("calamity_")) {
                restore.add(request);
                continue;
            }
            iterator.remove();
            var id = request.getOwnerUUID();
            if (id == null) continue;
            for (var chunk : request.getChunkPositionsToLoad()) {
                owners.computeIfAbsent(chunk, key -> new HashSet<>()).add(id);
            }
        }
        CalamityChunks.migrate(level, owners);
        if (requests.size() != before) data.m_77762_();
        return restore;
    }
}
