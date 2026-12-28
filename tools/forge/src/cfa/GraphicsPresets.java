package cfa;

import net.irisshaders.iris.Iris;
import net.minecraft.client.*;
import net.minecraft.client.gui.components.AbstractWidget;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.VideoSettingsScreen;
import net.minecraft.client.gui.screens.OptionsScreen;
import net.minecraft.network.chat.Component;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ScreenEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.Arrays;
import java.util.ArrayList;
import java.util.List;
import com.google.common.collect.ImmutableList;
import me.jellysquid.mods.sodium.client.gui.options.OptionGroup;
import me.jellysquid.mods.sodium.client.gui.options.OptionImpl;
import me.jellysquid.mods.sodium.client.gui.options.OptionPage;
import me.jellysquid.mods.sodium.client.gui.options.control.CyclingControl;
import me.jellysquid.mods.sodium.client.gui.options.storage.MinecraftOptionsStorage;
import org.embeddedt.embeddium.api.OptionGUIConstructionEvent;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
import toni.sodiumdynamiclights.DynamicLightsConfig;
import toni.sodiumdynamiclights.DynamicLightsMode;

@Mod.EventBusSubscriber(modid = "cfa_validator", value = Dist.CLIENT)
public final class GraphicsPresets {
    private static final String FRESH = "file/FreshAnimations_v1.10.4.zip";
    private static int freshIndex = Integer.MAX_VALUE;

    private record Preset(int render, int simulation, GraphicsStatus graphics, CloudStatus clouds,
                          ParticleStatus particles, double entities, int mipmap, boolean shadows, boolean shaders) {
        DynamicLightsMode light() {
            if (render <= 6) return DynamicLightsMode.SLOW;
            if (render <= 16) return DynamicLightsMode.FAST;
            return DynamicLightsMode.REALTIME;
        }
        boolean matches(Options o) {
            return o.m_231984_().m_231551_() == render && o.m_232001_().m_231551_() == simulation
                    && o.m_232060_().m_231551_() == graphics && o.m_232050_().m_231551_() == clouds
                    && o.m_231929_().m_231551_() == particles && o.m_232018_().m_231551_() == entities
                    && o.m_232119_().m_231551_() == mipmap && o.m_231818_().m_231551_() == shadows
                    && o.f_92117_.contains(FRESH) == (render >= 8)
                    && Iris.getIrisConfig().areShadersEnabled() == shaders
                    && DynamicLightsConfig.DYNAMIC_LIGHTS_MODE.get() == light();
        }

        void apply(Minecraft mc) throws IOException {
            Options o = mc.f_91066_;
            o.m_231984_().m_231514_(render);
            o.m_232001_().m_231514_(simulation);
            o.m_232060_().m_231514_(graphics);
            o.m_232050_().m_231514_(clouds);
            o.m_231929_().m_231514_(particles);
            o.m_232018_().m_231514_(entities);
            o.m_231818_().m_231514_(shadows);
            boolean reloadTextures = o.m_232119_().m_231551_() != mipmap;
            o.m_232119_().m_231514_(mipmap);
            var packs = mc.m_91099_();
            boolean fresh = render >= 8;
            if (fresh != o.f_92117_.contains(FRESH) && packs.m_10515_(FRESH)) {
                var selected = new ArrayList<>(packs.m_10523_());
                if (fresh) {
                    if (!selected.contains(FRESH)) selected.add(Math.min(freshIndex, selected.size()), FRESH);
                } else {
                    freshIndex = Math.max(0, selected.indexOf(FRESH));
                    selected.remove(FRESH);
                }
                packs.m_10509_(selected);
                // Vanilla saves options and reloads the changed resource pack list once.
                o.m_274546_(packs);
                reloadTextures = false;
            } else {
                o.m_92169_();
            }
            DynamicLightsConfig.DYNAMIC_LIGHTS_MODE.set(light());
            DynamicLightsConfig.DYNAMIC_LIGHTS_MODE.save();
            var iris = Iris.getIrisConfig();
            if (iris.areShadersEnabled() != shaders) {
                if (shaders && iris.getShaderPackName().isEmpty())
                    iris.setShaderPackName("Insanity-Shader-Universal-v1.650.zip");
                iris.setShadersEnabled(shaders);
                iris.save();
                Iris.reload();
            }
            if (reloadTextures) mc.m_91088_();
        }
    }

    private enum Choice {
        Potato(new Preset(4, 5, GraphicsStatus.FAST, CloudStatus.OFF, ParticleStatus.MINIMAL, .5, 0, false, false)),
        Low(new Preset(6, 5, GraphicsStatus.FAST, CloudStatus.OFF, ParticleStatus.MINIMAL, .75, 2, false, false)),
        Medium(new Preset(8, 6, GraphicsStatus.FANCY, CloudStatus.FAST, ParticleStatus.DECREASED, 1, 4, false, false)),
        High(new Preset(12, 8, GraphicsStatus.FANCY, CloudStatus.FANCY, ParticleStatus.ALL, 1, 4, true, false)),
        Very_High(new Preset(16, 10, GraphicsStatus.FANCY, CloudStatus.FANCY, ParticleStatus.ALL, 1.25, 4, true, false)),
        Ultra(new Preset(24, 12, GraphicsStatus.FANCY, CloudStatus.FANCY, ParticleStatus.ALL, 1.5, 4, true, true)),
        Custom(null);

        private final Preset preset;

        Choice(Preset preset) {
            this.preset = preset;
        }

        String displayName() {
            return name().replace('_', ' ');
        }
    }

    private static final List<Choice> PROFILES = Arrays.stream(Choice.values())
            .filter(choice -> choice != Choice.Custom).toList();

    private static Choice currentProfile(Options options) {
        for (Choice choice : PROFILES) {
            if (choice.preset.matches(options)) return choice;
        }
        return Choice.Custom;
    }

    private static Component label(Options options) {
        return Component.m_237110_("cfa.graphics.profile", currentProfile(options).displayName());
    }

    @Mod.EventBusSubscriber(modid = "cfa_validator", value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.MOD)
    public static final class XenonSetup {
        @SubscribeEvent
        public static void register(FMLClientSetupEvent setup) {
            OptionGUIConstructionEvent.BUS.addListener(event -> {
                var name = Component.m_237115_("cfa.graphics.title");
                var option = OptionImpl.createBuilder(Choice.class, new MinecraftOptionsStorage())
                        .setName(name).setTooltip(Component.m_237115_("cfa.graphics.apply_hint"))
                        .setControl(o -> new CyclingControl<>(o, Choice.class, Arrays.stream(Choice.values())
                                .map(c -> Component.m_237113_(c.displayName())).toArray(Component[]::new)))
                        .setBinding((options, choice) -> {
                            if (choice == Choice.Custom) return;
                            try { choice.preset.apply(Minecraft.m_91087_()); }
                            catch (IOException e) { throw new UncheckedIOException(e); }
                        }, GraphicsPresets::currentProfile).build();
                event.addPage(new OptionPage(name, ImmutableList.of(OptionGroup.createBuilder().add(option).build())));
            });
        }
    }

    @SubscribeEvent
    public static void addButton(ScreenEvent.Init.Post event) {
        Screen screen = event.getScreen();
        if (!(screen instanceof VideoSettingsScreen) && !(screen instanceof OptionsScreen)) return;
        Minecraft mc = Minecraft.m_91087_();
        int width = Math.min(152, screen.f_96543_ - 8);
        int x = 4;
        int y = 2;
        outer: for (int row = 2; row <= screen.f_96544_ - 20; row += 20) {
            for (int col : new int[]{4, screen.f_96543_ - width - 4}) {
                boolean free = true;
                for (var entry : screen.m_6702_()) {
                    if (entry instanceof AbstractWidget widget && widget.f_93624_
                            && col < widget.m_252754_() + widget.m_5711_() && col + width > widget.m_252754_()
                            && row < widget.m_252907_() + widget.m_93694_() && row + 18 > widget.m_252907_()) free = false;
                }
                if (free) { x = col; y = row; break outer; }
            }
        }
        event.addListener(Button.m_253074_(label(mc.f_91066_), b -> mc.m_91152_(new Selector(screen)))
                .m_252987_(x, y, width, 18).m_253136_());
    }

    private static final class Selector extends Screen {
        private final Screen parent;
        Selector(Screen parent) {
            super(Component.m_237115_("cfa.graphics.title"));
            this.parent = parent;
        }
        @Override protected void m_7856_() {
            int y = Math.max(2, (f_96544_ - 94) / 2);
            for (int i = 0; i < PROFILES.size(); i++) {
                Choice choice = PROFILES.get(i);
                Preset p = choice.preset;
                Button button = Button.m_253074_(Component.m_237113_(choice.displayName()), b -> {
                    try {
                        p.apply(f_96541_);
                        m_7379_();
                    } catch (IOException error) {
                        b.m_93666_(Component.m_237113_(error.getMessage()));
                    }
                }).m_252987_(f_96543_ / 2 - 103 + i % 2 * 106, y + i / 2 * 22, 100, 20).m_253136_();
                button.m_257544_(Tooltip.m_257550_(Component.m_237110_("cfa.graphics.details",
                        p.render, p.simulation, p.shaders ? "ON" : "OFF")));
                m_142416_(button);
            }
            m_142416_(Button.m_253074_(Component.m_237115_("gui.back"), b -> m_7379_())
                    .m_252987_(f_96543_ / 2 - 50, y + 70, 100, 20).m_253136_());
        }
        @Override public void m_7379_() { f_96541_.m_91152_(parent); }
    }
}
