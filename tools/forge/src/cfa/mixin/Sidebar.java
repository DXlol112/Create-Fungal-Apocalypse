package cfa.mixin;

import dev.ftb.mods.ftblibrary.sidebar.SidebarGroupGuiButton;
import dev.ftb.mods.ftblibrary.sidebar.SidebarGuiButton;
import io.wispforest.accessories.client.gui.AccessoriesScreen;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.gui.screens.recipebook.RecipeUpdateListener;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import java.util.List;

@Mixin(value = SidebarGroupGuiButton.class, remap = false)
abstract class Sidebar {
    @Shadow @Final private List<SidebarGuiButton> buttons;

    // FTB computes hitboxes, tooltips and JEI's excluded area from these same positions.
    @Inject(method = "m_88315_", at = @At(value = "INVOKE", ordinal = 0,
            target = "Ldev/ftb/mods/ftblibrary/sidebar/SidebarGroupGuiButton;m_252865_(I)V"))
    private void position(GuiGraphics graphics, int mouseX, int mouseY, float delta, CallbackInfo callback) {
        if (!(Minecraft.m_91087_().f_91080_ instanceof AbstractContainerScreen<?> screen) || buttons.isEmpty()) return;
        int left = screen.getGuiLeft();
        if (screen instanceof AccessoriesScreen accessories) left -= accessories.getPanelWidth() + 16;
        if (screen instanceof RecipeUpdateListener recipe && recipe.m_5564_().m_100385_()) left -= 150;
        int columns = Math.min(2, Math.max(1, (left - 4) / 17));
        int x = left - 3 - columns * 17;
        int y = screen.getGuiTop();
        if (x < 0) {
            columns = Math.min(buttons.size(), Math.max(1, screen.f_96543_ / 17));
            x = Math.max(0, screen.getGuiLeft());
            x = Math.min(x, screen.f_96543_ - columns * 17);
            y = Math.max(0, y - 4 - 17 * ((buttons.size() + columns - 1) / columns));
        }
        for (int i = 0; i < buttons.size(); i++) {
            buttons.get(i).x = x + i % columns * 17;
            buttons.get(i).y = y + i / columns * 17;
        }
    }
}
