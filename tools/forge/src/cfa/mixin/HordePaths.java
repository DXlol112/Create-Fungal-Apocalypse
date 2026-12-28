package cfa.mixin;

import cfa.HordeNavigation;
import com.Harbinger.Spore.Sentities.BasicInfected.InfectedHuman;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.PathNavigationRegion;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.level.pathfinder.PathFinder;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.Set;

@Mixin(value = PathFinder.class, remap = false)
abstract class HordePaths {
    @Unique private HordeNavigation.Request cfa$request;

    @Inject(method = "m_77427_", at = @At("HEAD"), cancellable = true)
    private void cfa$reuse(PathNavigationRegion region, Mob mob, Set<BlockPos> targets, float range,
                           int reach, float scale, CallbackInfoReturnable<Path> result) {
        if (mob.getClass() != InfectedHuman.class) return;
        if (cfa$request == null) cfa$request = new HordeNavigation.Request();
        var shared = cfa$request.start(mob, targets, range, reach, scale);
        if (shared != null) result.setReturnValue(shared);
    }

    @Inject(method = "m_77427_", at = @At("RETURN"))
    private void cfa$complete(PathNavigationRegion region, Mob mob, Set<BlockPos> targets, float range,
                              int reach, float scale, CallbackInfoReturnable<Path> result) {
        if (cfa$request != null) cfa$request.finish(result.getReturnValue());
    }
}

@Mixin(value = LevelChunk.class, remap = false)
abstract class HordeBlockChanges {
    @Inject(method = "m_6978_", at = @At("RETURN"))
    private void cfa$changed(BlockPos pos, BlockState state, boolean moving, CallbackInfoReturnable<BlockState> old) {
        if (old.getReturnValue() != null && old.getReturnValue() != state)
            HordeNavigation.changed(((LevelChunk) (Object) this).m_62953_(), pos);
    }
}
