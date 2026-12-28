package cfa.mixin;

import cfa.ShipFrames;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.Iterator;
import java.util.Map;
import java.util.Set;

// VS 2.4.11, core cf208d8b56. The server drains a FIFO between the previous-transform
// snapshot and the next game frame. Membership is fixed during this synchronous loop.
// Never modify the physics thread's queue, velocities, transforms or chunk tickets.
@Mixin(targets = "org.valkyrienskies.core.impl.shadow.FH", remap = false)
abstract class ShipFrameDrain {
    @Unique private final ShipFrames cfa$frames = new ShipFrames();

    @Inject(method = "b()Lorg/valkyrienskies/core/impl/shadow/FG;", at = @At("HEAD"))
    private void cfa$begin(CallbackInfoReturnable<?> result) {
        cfa$frames.begin();
    }

    // VS reaches this last check only after both loaded-ship and physics-entity
    // lookups have failed. Preserve the first warning and every ground body check.
    @Redirect(method = "b()Lorg/valkyrienskies/core/impl/shadow/FG;", at = @At(value = "INVOKE",
            target = "Ljava/util/Map;containsValue(Ljava/lang/Object;)Z"))
    private boolean cfa$ground(Map<?, ?> ground, Object id) {
        boolean found = ground.containsValue(id);
        if (!found && id instanceof Long number) cfa$frames.missing(number);
        return found;
    }

    @Redirect(method = "b()Lorg/valkyrienskies/core/impl/shadow/FG;", at = @At(value = "INVOKE",
            target = "Ljava/util/Set;iterator()Ljava/util/Iterator;", ordinal = 0))
    private Iterator<?> cfa$updates(Set<?> updates) {
        return cfa$frames.entries(updates);
    }
}
