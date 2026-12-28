package cfa.mixin;

import net.minecraft.util.ClassInstanceMultiMap;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

import java.util.List;

@Mixin(value = ClassInstanceMultiMap.class, remap = false)
public interface SectionMembers {
    @Accessor("f_13529_")
    List<?> cfa$members();
}
