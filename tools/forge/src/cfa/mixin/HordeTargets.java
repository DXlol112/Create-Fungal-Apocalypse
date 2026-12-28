package cfa.mixin;

import cfa.HordeTargetsGoal;
import com.Harbinger.Spore.Sentities.BasicInfected.InfectedHuman;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.function.Predicate;

@Mixin(targets = "com.Harbinger.Spore.Sentities.BaseEntities.Infected", remap = false)
abstract class HordeTargets {
    @Redirect(method = "addTargettingGoals", require = 2, at = @At(value = "NEW",
            target = "net/minecraft/world/entity/ai/goal/target/NearestAttackableTargetGoal"))
    private NearestAttackableTargetGoal<LivingEntity> cfa$targets(Mob owner, Class<LivingEntity> type,
                                                                  boolean sight, Predicate<LivingEntity> test) {
        if (owner.getClass() == InfectedHuman.class && type == LivingEntity.class)
            return new HordeTargetsGoal(owner, type, sight, test);
        return new NearestAttackableTargetGoal<>(owner, type, sight, test);
    }
}

// Monster Hunter Villager 1.2.1 serializes every living entity solely to read
// VillagerData.profession. Spore's ordinary infected human writes no VillagerData.
@Mixin(targets = "net.mcreator.monsterhuntervillager.procedures.EntityTickProcedure$14", remap = false)
abstract class HunterProfession {
    @Shadow @Final Entity val$entity;

    @Inject(method = "getValue", at = @At("HEAD"), cancellable = true)
    private void cfa$profession(CallbackInfoReturnable<String> result) {
        if (val$entity.getClass() == InfectedHuman.class) result.setReturnValue("");
    }
}
