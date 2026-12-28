package cfa.mixin;

import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import net.irisshaders.iris.pathways.HandRenderer;
import net.irisshaders.iris.shaderpack.materialmap.WorldRenderingSettings;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderBuffers;
import org.spongepowered.asm.mixin.Mixin;

@Mixin(value = RenderBuffers.class, remap = false)
abstract class HandBuffers {
    // Oculus also cancels at HEAD, so wrap the getter including its early return.
    @WrapMethod(method = "m_110104_")
    private MultiBufferSource.BufferSource cfa$handBuffers(Operation<MultiBufferSource.BufferSource> original) {
        // TaCZ asks for the global source while drawing the gun. Reusing the world source
        // here discards its pending translucent segments without releasing their buffers.
        if (WorldRenderingSettings.INSTANCE.shouldSeparateEntityDraws() && HandRenderer.INSTANCE.isActive()) {
            return HandRenderer.INSTANCE.getBufferSource();
        }
        return original.call();
    }
}
