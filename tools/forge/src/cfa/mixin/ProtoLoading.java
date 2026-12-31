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

import java.util.Collection;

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
        var requests = data.getRequests();
        if (requests.removeIf(request -> request.getRequestID().startsWith("hivemind_")
                || CalamityChunks.migrate((ServerLevel) event.getLevel(), request))) {
            data.m_77762_();
        }
        // Spore shares one static map across levels. Its restore loop issues tickets
        // in the event level, even for requests saved in another dimension.
        return requests.stream().filter(request -> request.getDimension() == event.getLevel()).toList();
    }
}
