package cfa.mixin;

import cfa.SporeCombat;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.FallingBlockEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(targets = {"com.Harbinger.Spore.Sentities.BaseEntities.Calamity",
        "com.Harbinger.Spore.Sentities.BaseEntities.Infected",
        "com.Harbinger.Spore.Sentities.BasicInfected.Bairn",
        "com.Harbinger.Spore.Sentities.Calamities.Howitzer",
        "com.Harbinger.Spore.Sentities.Calamities.Howitzer$SearchAroundGoal",
        "com.Harbinger.Spore.Sentities.Organoids.Proto",
        "com.Harbinger.Spore.Sentities.Organoids.Womb",
        "com.Harbinger.Spore.Sentities.Utility.InfestedConstruct",
        "com.Harbinger.Spore.Sentities.Utility.InfestedConstruct$SearchAroundGoal",
        "com.Harbinger.Spore.Sentities.Utility.Specter",
        "com.Harbinger.Spore.Sentities.Utility.TumoroidNuke",
        "com.Harbinger.Spore.Sentities.Utility.Vanguard"}, remap = false)
abstract class SporeMobBreaking {
    @Redirect(method = "*", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/Level;m_46953_(Lnet/minecraft/core/BlockPos;ZLnet/minecraft/world/entity/Entity;)Z"))
    private boolean cfa$sporebreakingBlock(Level level, BlockPos pos, boolean drops, Entity source) {
        return !SporeCombat.protects("spore_breaking", level.m_8055_(pos)) && level.m_46953_(pos, drops, source);
    }
}

@Mixin(targets = {"com.Harbinger.Spore.Sentities.EvolvedInfected.Brute",
        "com.Harbinger.Spore.Sentities.Hyper.Ogre",
        "com.Harbinger.Spore.Sentities.Utility.InfestedConstruct"}, remap = false)
abstract class SporeBlockPickup {
    @Redirect(method = "*", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/Level;m_46961_(Lnet/minecraft/core/BlockPos;Z)Z"))
    private boolean cfa$sporebreakingBlock(Level level, BlockPos pos, boolean drops) {
        return !SporeCombat.protects("spore_breaking", level.m_8055_(pos)) && level.m_46961_(pos, drops);
    }
}

@Mixin(targets = {"com.Harbinger.Spore.Sentities.AI.InfectedConsumeFromRemains",
        "com.Harbinger.Spore.Sentities.Utility.InfectionTendril",
        "com.Harbinger.Spore.Sentities.Utility.Vanguard$VanguardFireGoal"}, remap = false)
abstract class SporeRemoval {
    @Redirect(method = "*", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/Level;m_7471_(Lnet/minecraft/core/BlockPos;Z)Z"))
    private boolean cfa$sporebreakingBlock(Level level, BlockPos pos, boolean moving) {
        return !SporeCombat.protects("spore_breaking", level.m_8055_(pos)) && level.m_7471_(pos, moving);
    }
}

@Mixin(targets = {"com.Harbinger.Spore.ExtremelySusThings.Utilities"}, remap = false)
abstract class SporeBlast {
    @Redirect(method = "explodeCircle(Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/world/entity/Entity;Lnet/minecraft/core/BlockPos;DFLnet/minecraft/core/particles/ParticleOptions;ZDLjava/util/function/Predicate;)V", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/server/level/ServerLevel;m_7471_(Lnet/minecraft/core/BlockPos;Z)Z"))
    private static boolean cfa$explosionsBlock(ServerLevel level, BlockPos pos, boolean moving) {
        return !SporeCombat.protects("explosions", level.m_8055_(pos)) && level.m_7471_(pos, moving);
    }
}

@Mixin(targets = {"com.Harbinger.Spore.Sentities.Calamities.Howitzer"}, remap = false)
abstract class HowitzerCollapse {
    @Redirect(method = "damageStomp", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/item/FallingBlockEntity;m_201971_(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;)Lnet/minecraft/world/entity/item/FallingBlockEntity;"))
    private FallingBlockEntity cfa$fall(Level level, BlockPos pos, BlockState replacement) {
        if (SporeCombat.protects("spore_collapse", level.m_8055_(pos))) return null;
        return FallingBlockEntity.m_201971_(level, pos, replacement);
    }

    @Redirect(method = "damageStomp", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/server/level/ServerLevel;m_7471_(Lnet/minecraft/core/BlockPos;Z)Z"))
    private boolean cfa$sporecollapseBlock(ServerLevel level, BlockPos pos, boolean moving) {
        return !SporeCombat.protects("spore_collapse", level.m_8055_(pos)) && level.m_7471_(pos, moving);
    }
}

@Mixin(targets = {"com.Harbinger.Spore.Sentities.Calamities.Hohlfresser"}, remap = false)
abstract class HohlfresserCollapse {
    @Redirect(method = "tryAndCrumbleBlocks", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/item/FallingBlockEntity;m_201971_(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;)Lnet/minecraft/world/entity/item/FallingBlockEntity;"))
    private FallingBlockEntity cfa$fall(Level level, BlockPos pos, BlockState replacement) {
        if (SporeCombat.protects("spore_collapse", level.m_8055_(pos))) return null;
        return FallingBlockEntity.m_201971_(level, pos, replacement);
    }

    @Redirect(method = "tryAndCrumbleBlocks", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/Level;m_7471_(Lnet/minecraft/core/BlockPos;Z)Z"))
    private boolean cfa$sporecollapseBlock(Level level, BlockPos pos, boolean moving) {
        return !SporeCombat.protects("spore_collapse", level.m_8055_(pos)) && level.m_7471_(pos, moving);
    }
}

@Mixin(targets = {"com.Harbinger.Spore.Sentities.FoliageSpread"}, remap = false)
interface SporeFoliage {
    @Inject(method = "convertBlocks", at = @At("HEAD"), cancellable = true)
    private void cfa$protectTable(BlockState state, Level level, BlockPos pos, CallbackInfo ci) {
        if (SporeCombat.protects("spore_infection", state)) ci.cancel();
    }

    @Inject(method = {"convertFromJson", "convertWood"}, at = @At("HEAD"), cancellable = true)
    private void cfa$protectConversion(Level level, BlockState state, BlockPos pos, CallbackInfo ci) {
        if (SporeCombat.protects("spore_infection", state)) ci.cancel();
    }

    @Redirect(method = "convertWood", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/item/FallingBlockEntity;m_201971_(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;)Lnet/minecraft/world/entity/item/FallingBlockEntity;"))
    private FallingBlockEntity cfa$fall(Level level, BlockPos pos, BlockState replacement) {
        if (SporeCombat.protects("spore_collapse", level.m_8055_(pos))) return null;
        return FallingBlockEntity.m_201971_(level, pos, replacement);
    }
}

@Mixin(targets = {"com.Harbinger.Spore.Sentities.CasingGenerator"}, remap = false)
interface SporeCasing {
    @Redirect(method = "generateChasing(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/entity/Entity;II)V", slice = @Slice(from = @At(value = "FIELD",
            target = "Lcom/Harbinger/Spore/Core/SConfig$DataGen;block_infection:Lnet/minecraftforge/common/ForgeConfigSpec$ConfigValue;")),
            at = @At(value = "INVOKE", ordinal = 0, target = "Lnet/minecraft/world/level/Level;m_7731_(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z"))
    private boolean cfa$protectConversion(Level level, BlockPos pos, BlockState replacement, int flags) {
        return !SporeCombat.protects("spore_infection", level.m_8055_(pos))
                && level.m_7731_(pos, replacement, flags);
    }
}

@Mixin(targets = {"com.Harbinger.Spore.Sentities.Utility.InfectionTendril"}, remap = false)
abstract class SporeTendril {
    @Redirect(method = "Spread", slice = @Slice(from = @At(value = "FIELD",
            target = "Lcom/Harbinger/Spore/Core/SConfig$DataGen;block_infection:Lnet/minecraftforge/common/ForgeConfigSpec$ConfigValue;")),
            at = @At(value = "INVOKE", ordinal = 0, target = "Lnet/minecraft/world/level/Level;m_7731_(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z"))
    private boolean cfa$protectConversion(Level level, BlockPos pos, BlockState replacement, int flags) {
        return !SporeCombat.protects("spore_infection", level.m_8055_(pos))
                && level.m_7731_(pos, replacement, flags);
    }
}
