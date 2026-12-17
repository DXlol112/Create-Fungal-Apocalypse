package cfa.mixin;

import cfa.EntityCleanup;
import com.Harbinger.Spore.Sentities.BaseEntities.Infected;
import com.Harbinger.Spore.Sentities.BaseEntities.Organoid;
import com.Harbinger.Spore.Sentities.BasicInfected.InfectedHuman;
import net.minecraft.world.entity.Mob;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(value = Mob.class, remap = false)
abstract class IdleTickCost {
    @Unique private long cfa$start;

    @Inject(method = "m_8119_", at = @At("HEAD"))
    private void cfa$timing(CallbackInfo ci) {
        if (EntityCleanup.sampling() && (Object) this instanceof InfectedHuman human
                && !human.m_9236_().f_46443_ && human.m_5448_() == null) cfa$start = System.nanoTime();
    }

    @Inject(method = "m_8119_", at = @At("RETURN"))
    private void cfa$elapsed(CallbackInfo ci) {
        if (cfa$start != 0) {
            EntityCleanup.recordTick((InfectedHuman) (Object) this, System.nanoTime() - cfa$start);
            cfa$start = 0;
        }
    }
}

@Mixin(targets = "com.Harbinger.Spore.sEvents.HandlerEvents", remap = false)
abstract class SporeCleanup {
    // Keep Spore's projectile and scent cleanup, blacklist and all unrelated tick logic.
    @Redirect(method = "cleanUpMobs", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/Entity;m_8077_()Z"))
    private static boolean cfa$protected(Entity entity) {
        return entity.m_8077_() || ((entity instanceof Infected || entity instanceof Organoid)
                && EntityCleanup.enabled());
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.BaseEntities.Infected", remap = false)
abstract class SporeRemains {
    @Redirect(method = "placeRemains", require = 2, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/Level;m_7731_(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z"))
    private boolean cfa$track(Level level, BlockPos pos, BlockState state, int flags) {
        boolean placed = level.m_7731_(pos, state, flags);
        if (placed) EntityCleanup.record(level, pos, state);
        return placed;
    }
}
