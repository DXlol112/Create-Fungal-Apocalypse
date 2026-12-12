package cfa;

import com.google.gson.JsonParser;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.ForgeConfigSpec;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.level.ExplosionEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.ForgeRegistries;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

public final class SporeCombat {
    private static final UUID FOLLOW_MODIFIER = UUID.fromString("eb274bb9-fdd6-4bab-91ca-5ac98e70046d");
    private static final Map<ResourceLocation, Map<String, ForgeConfigSpec.DoubleValue>> MOBS = new HashMap<>();
    private static final Map<String, ForgeConfigSpec.ConfigValue<List<? extends String>>> BLOCKS = new HashMap<>();
    private static ForgeConfigSpec spec;

    static void register(FMLJavaModLoadingContext context) throws Exception {
        var builder = new ForgeConfigSpec.Builder();
        builder.push("block_protection");
        for (String kind : List.of("explosions", "spore_breaking", "spore_collapse", "spore_infection")) {
            BLOCKS.put(kind, builder.defineListAllowEmpty(List.of(kind), List::of,
                    v -> v instanceof String s && s.contains(":") && ResourceLocation.m_135820_(s) != null));
        }
        builder.pop().push("mobs");
        try (var input = SporeCombat.class.getResourceAsStream("/cfa/spore-defaults.json");
             var reader = new InputStreamReader(input, StandardCharsets.UTF_8)) {
            var schema = JsonParser.parseReader(reader).getAsJsonObject();
            var comments = schema.getAsJsonObject("comments");
            for (var entry : schema.getAsJsonObject("mobs").entrySet()) {
                var fields = new HashMap<String, ForgeConfigSpec.DoubleValue>();
                MOBS.put(new ResourceLocation(entry.getKey()), fields);
                builder.push(entry.getKey());
                for (var field : entry.getValue().getAsJsonObject().entrySet()) {
                    double original = field.getValue().getAsDouble();
                    builder.comment(comments.get(field.getKey()).getAsString());
                    fields.put(field.getKey(), builder.defineInRange(field.getKey(), original,
                            original < 0 ? -1.0 : 0.0, Double.MAX_VALUE));
                }
                builder.pop();
            }
        }
        spec = builder.pop().build();
        context.registerConfig(ModConfig.Type.SERVER, spec, "cfa-spore-combat.toml");
        MinecraftForge.EVENT_BUS.addListener(SporeCombat::onEntityJoin);
        MinecraftForge.EVENT_BUS.addListener(EventPriority.LOWEST, SporeCombat::onExplosion);
    }

    private static ForgeConfigSpec.DoubleValue field(Entity entity, String key) {
        if (spec == null || !spec.isLoaded() || entity.m_9236_().f_46443_) return null;
        var fields = MOBS.get(ForgeRegistries.ENTITY_TYPES.getKey(entity.m_6095_()));
        return fields == null ? null : fields.get(key);
    }

    // Use the mod's actual calculation for unchanged settings, including variant-specific ranges.
    public static double distance(Entity entity, String key, double original) {
        var setting = field(entity, key);
        if (setting == null || setting.get().equals(setting.getDefault()) || setting.get() < 0) return original;
        return setting.get();
    }

    public static double squared(Entity entity, String key, double original) {
        double fixed = distance(entity, key, -1.0);
        return fixed < 0 ? original : fixed * fixed;
    }

    public static boolean canStart(Mob mob) {
        var maximum = field(mob, "ranged_max");
        if (maximum == null || mob.m_5448_() == null) return true;
        double squaredDistance = mob.m_20280_(mob.m_5448_());
        if (maximum.get() >= 0 && squaredDistance > maximum.get() * maximum.get()) return false;
        // Existing per-species predicates handle their own minimum and alternative height checks.
        var minimum = field(mob, "ranged_min");
        return minimum == null || minimum.getDefault() != 0.0 || squaredDistance >= minimum.get() * minimum.get();
    }

    private static void onEntityJoin(EntityJoinLevelEvent event) {
        if (!(event.getEntity() instanceof Mob mob) || event.getLevel().f_46443_) return;
        var setting = field(mob, "follow_range");
        if (setting == null) return;
        var attr = mob.m_21051_(Attributes.f_22277_);
        if (attr == null) return;
        attr.m_22120_(FOLLOW_MODIFIER);
        if (!setting.get().equals(setting.getDefault()))
            attr.m_22118_(new AttributeModifier(FOLLOW_MODIFIER, "CFA follow range",
                    setting.get() - attr.m_22115_(), AttributeModifier.Operation.ADDITION));
    }

    public static boolean protects(String kind, BlockState state) {
        if (spec == null || !spec.isLoaded()) return false;
        var ids = BLOCKS.get(kind).get();
        return !ids.isEmpty() && ids.contains(ForgeRegistries.BLOCKS.getKey(state.m_60734_()).toString());
    }

    private static void onExplosion(ExplosionEvent.Detonate event) {
        if (event.getLevel().f_46443_ || BLOCKS.get("explosions").get().isEmpty()) return;
        event.getAffectedBlocks().removeIf(pos -> protects("explosions", event.getLevel().m_8055_(pos)));
    }
}
