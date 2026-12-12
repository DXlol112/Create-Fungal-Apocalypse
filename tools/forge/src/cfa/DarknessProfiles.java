package cfa;

import com.alaharranhonor.vd.config.ClientConfigs;
import net.minecraft.client.Minecraft;
import net.minecraft.world.level.Level;
import net.minecraftforge.common.ForgeConfigSpec;
import net.minecraftforge.fml.event.config.ModConfigEvent;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

public final class DarknessProfiles {
    private static final ForgeConfigSpec.DoubleValue SHADERS;
    private static final ForgeConfigSpec.DoubleValue VANILLA;
    private static final ForgeConfigSpec SPEC;
    private static boolean usingShaders;
    private static float newMoonScale = 1f;
    private static volatile float multiplier = 1.27f;

    static {
        var builder = new ForgeConfigSpec.Builder();
        SHADERS = builder.comment("Brightness increase for dark pixels, percent, with an active Oculus pipeline.")
                .defineInRange("with_shaders_percent", 17.0, 0.0, 100.0);
        VANILLA = builder.comment("Brightness increase for dark pixels, percent, without shaders.")
                .defineInRange("without_shaders_percent", 27.0, 0.0, 100.0);
        SPEC = builder.build();
    }

    static void register(FMLJavaModLoadingContext context) {
        context.registerConfig(ModConfig.Type.CLIENT, SPEC, "cfa-darkness-client.toml");
        context.getModEventBus().addListener(DarknessProfiles::configChanged);
    }

    private static void configChanged(ModConfigEvent event) {
        if (event.getConfig().getSpec() == SPEC && !(event instanceof ModConfigEvent.Unloading))
            refreshMultiplier();
    }

    public static void select(boolean shaders, String packName) {
        usingShaders = shaders;
        // The bundled shaders retain more moonlight at the darker phases than the normal lightmap.
        newMoonScale = !shaders || packName == null ? 1f : switch (packName) {
            case "Insanity-Shader-Universal-v1.650.zip" -> 0.41f;
            case "Hysteria-Shader-RemainsOfChaos-Edition-v1.0.0.zip" -> 0.70f;
            default -> 1f;
        };
        refreshMultiplier();
    }

    private static void refreshMultiplier() {
        if (SPEC.isLoaded()) multiplier = 1f + (usingShaders ? SHADERS : VANILLA).get().floatValue() / 100f;
    }

    public static float brighten(float keep) {
        return Math.min(1f, keep * multiplier * outdoorMoonScale(keep));
    }

    private static float outdoorMoonScale(float keep) {
        if (newMoonScale == 1f || !ClientConfigs.moonPhase.get()) return 1f;
        var client = Minecraft.m_91087_();
        var level = client.f_91073_;
        var player = client.f_91074_;
        if (level == null || player == null || !Level.f_46428_.equals(level.m_46472_())) return 1f;
        long timeOfDay = Math.floorMod(level.m_46468_(), 24000L);
        float moonPhase = (4 - Math.abs(4 - level.m_46941_())) / 4f;
        if (moonPhase == 0f) return 1f;
        if (timeOfDay <= 13000 || timeOfDay >= 23000 || !level.m_45527_(player.m_20183_().m_7494_())) return 1f;

        float night = Math.min(1f, Math.min(timeOfDay - 13000, 23000 - timeOfDay) / 1000f);
        float darkness = Math.min(1f, (1f - keep) / 0.7f);
        return 1f - (1f - newMoonScale) * moonPhase * night * darkness;
    }
}
