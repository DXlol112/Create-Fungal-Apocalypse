package cfa.mixin;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.network.chat.Component;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import java.util.Locale;
import org.lwjgl.glfw.GLFW;

@Mixin(value = InputConstants.Key.class, remap = false)
abstract class KeyNames {
    @Shadow public abstract String m_84874_();
    @Shadow public abstract int m_84873_();

    @Inject(method = "m_84875_", at = @At("HEAD"), cancellable = true)
    private void physicalName(CallbackInfoReturnable<Component> result) {
        String key = m_84874_();
        String name;
        if (key.startsWith("key.mouse.")) {
            String suffix = key.substring("key.mouse.".length());
            name = "Mouse " + switch (suffix) {
                case "left" -> "1";
                case "right" -> "2";
                case "middle" -> "3";
                default -> suffix;
            };
        } else if (key.startsWith("scancode.")) {
            for (int code = GLFW.GLFW_KEY_SPACE; code <= GLFW.GLFW_KEY_LAST; code++) {
                if (GLFW.glfwGetKeyScancode(code) == m_84873_()) {
                    result.setReturnValue(InputConstants.Type.KEYSYM.m_84895_(code).m_84875_());
                    return;
                }
            }
            name = "Scan " + m_84873_();
        } else if (key.startsWith("key.keyboard.") && !key.endsWith(".unknown")) {
            String suffix = key.substring("key.keyboard.".length());
            name = switch (suffix) {
                case "left.control" -> "Left Ctrl";
                case "right.control" -> "Right Ctrl";
                case "escape" -> "Esc";
                case "slash" -> "/";
                case "backslash" -> "\\";
                case "comma" -> ",";
                case "period" -> ".";
                case "minus" -> "-";
                case "equal" -> "=";
                case "semicolon" -> ";";
                case "apostrophe" -> "'";
                case "left.bracket" -> "[";
                case "right.bracket" -> "]";
                case "grave.accent" -> String.valueOf((char)96);
                default -> {
                    var words = new StringBuilder();
                    for (String word : suffix.split("\\.")) {
                        if (words.length() > 0) words.append(' ');
                        words.append(word.substring(0, 1).toUpperCase(Locale.ROOT)).append(word.substring(1));
                    }
                    yield words.toString();
                }
            };
        } else return;
        result.setReturnValue(Component.m_237113_(name));
    }
}
