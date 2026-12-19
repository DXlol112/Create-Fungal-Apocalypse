package cfa.mixin;

import cfa.CollisionCandidates;
import cfa.SwarmCollisions;
import com.Harbinger.Spore.Sentities.BasicInfected.InfectedHuman;
import me.jellysquid.mods.lithium.common.entity.pushable.EntityPushablePredicate;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ClassInstanceMultiMap;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.entity.EntitySection;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Dynamic;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.RandomAccess;

@Mixin(value = EntitySection.class, priority = 1100, remap = false)
abstract class HordeNeighbors {
    @Unique private int cfa$revision;

    // A remove and an add in the same tick can leave the size unchanged.
    @Inject(method = "m_188346_", at = @At("HEAD"))
    private void cfa$add(CallbackInfo ci) {
        cfa$revision++;
    }

    @Inject(method = "m_188355_", at = @At("HEAD"))
    private void cfa$remove(CallbackInfoReturnable<Boolean> ci) {
        cfa$revision++;
    }

    // Filter early in Radium's dense-section pass, before building the push list.
    @Dynamic
    @Redirect(method = "collectPushableEntities", require = 0, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/util/ClassInstanceMultiMap;iterator()Ljava/util/Iterator;"))
    private Iterator<?> cfa$nearby(ClassInstanceMultiMap<?> map, Level world, Entity source, AABB area,
                                    EntityPushablePredicate<?> test, ArrayList<Entity> result) {
        if (world instanceof ServerLevel && source instanceof InfectedHuman && map.size() >= 24) {
            var entities = ((SectionMembers) map).cfa$members();
            if (entities instanceof RandomAccess) {
                var candidates = SwarmCollisions.candidates(entities, cfa$revision, source);
                return new CollisionCandidates(candidates, area, source);
            }
        }
        return map.iterator();
    }
}

@Mixin(value = LivingEntity.class, remap = false)
abstract class SwarmContacts {
    // Cover small sections, Radium's alternative list and vanilla. The server uses
    // the same local for pushing and cramming. Do not edit the world's entity list.
    @ModifyVariable(method = "m_6138_", at = @At("STORE"), ordinal = 0)
    private List<Entity> cfa$contacts(List<Entity> entities) {
        return SwarmCollisions.contacts((Entity) (Object) this, entities);
    }
}
