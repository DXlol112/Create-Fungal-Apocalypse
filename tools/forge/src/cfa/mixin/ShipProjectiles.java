package cfa.mixin;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

// Space War 0.6.18 targets the old VS physics pipeline. Its callback never
// advances ship rounds on VS 2.4.11, but the normal server tick still tests hits.
@Mixin(targets = "net.shao.valkyrien_space_war.projectile.base.VSSWProjectile", remap = false)
abstract class ShipProjectiles {
    @Shadow @Final protected Level level;
    @Shadow @Final protected int physicsTicksPerGameTick;
    @Shadow protected boolean isVsPhyTick;
    @Shadow protected float blockDamage;
    @Shadow public abstract void vsPhyTick();
    @Shadow public abstract void remove();

    // At this branch Space War has already checked the shield and traced the
    // segment. A hit can hand movement back to the ordinary projectile path.
    @Inject(method = "tick()V", at = @At(value = "FIELD",
            target = "Lnet/shao/valkyrien_space_war/projectile/base/VSSWProjectile;isVsPhyTick:Z"),
            require = 1, allow = 1)
    private void cfa$advanceShipRound(CallbackInfo ci) {
        if (isVsPhyTick) {
            for (int step = 0; step < physicsTicksPerGameTick; step++) vsPhyTick();
        }
    }

    // A negative destroy speed means unbreakable. Subtracting it from the
    // penetration budget lets rounds pass through bedrock and load more chunks.
    @Inject(method = "onHitBlock(Lnet/minecraft/core/BlockPos;)V", at = @At("HEAD"), cancellable = true)
    private void cfa$stopAtBarrier(BlockPos pos, CallbackInfo ci) {
        if (blockDamage > 0 && level.m_8055_(pos).m_60800_(level, pos) < 0) {
            isVsPhyTick = false;
            blockDamage = 0;
            // Space War marks the round first, then unregisters it at the end of tick.
            remove();
            ci.cancel();
        }
    }
}
