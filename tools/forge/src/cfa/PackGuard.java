package cfa;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLPaths;
import net.minecraftforge.fml.loading.FMLEnvironment;
import java.io.InputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.DigestInputStream;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;

@Mod("cfa_validator")
public final class PackGuard {
    static String sha256(Path path) throws IOException, NoSuchAlgorithmException {
        var digest = MessageDigest.getInstance("SHA-256");
        try (InputStream input = new DigestInputStream(Files.newInputStream(path), digest)) {
            input.transferTo(java.io.OutputStream.nullOutputStream());
        }
        return HexFormat.of().formatHex(digest.digest());
    }

    public PackGuard(FMLJavaModLoadingContext context) throws Exception {
        if (FMLEnvironment.dist.isClient()) DarknessProfiles.register(context);
        else {
            MinecraftForge.EVENT_BUS.addListener(ProtoChunks::tick);
            CalamityChunks.register();
            Hibernation.register(context);
        }
        SporeCombat.register(context);
        EntityCleanup.register(context);
        HordeNavigation.register(context);
        Path instance = FMLPaths.GAMEDIR.get();
        String side = FMLEnvironment.dist.isClient() ? "client" : "server";
        Path log = instance.resolve("logs/cfa-mod-validation.log");
        Files.createDirectories(log.getParent());
        try {
            var inventory = JsonParser.parseString(Files.readString(
                    instance.resolve("config/cfa/required-mods.json"))).getAsJsonObject();
            Map<String, String> missing = new HashMap<>();
            for (var entry : inventory.getAsJsonArray("mods")) {
                JsonObject row = entry.getAsJsonObject();
                for (var target : row.getAsJsonArray("sides")) {
                    if (side.equals(target.getAsString())) {
                        missing.put(row.get("sha256").getAsString(), row.get("filename").getAsString());
                    }
                }
            }
            if (missing.isEmpty()) throw new IOException("Empty CFA inventory for " + side);
            var errors = new ArrayList<String>();
            try (var jars = Files.newDirectoryStream(instance.resolve("mods"), "*.jar")) {
                for (Path jar : jars) {
                    if (missing.remove(sha256(jar)) == null) {
                        errors.add("Unexpected, duplicate or modified JAR: " + jar.getFileName());
                    }
                }
            }
            JsonObject tbmg = inventory.getAsJsonObject("client_tbmg");
            boolean loadTbmg = side.equals("client") && tbmg != null
                    && missing.remove(tbmg.get("sha256").getAsString()) != null;
            if (side.equals("client") && inventory.has("optional_client_hashes")) {
                for (var hash : inventory.getAsJsonArray("optional_client_hashes")) {
                    missing.remove(hash.getAsString());
                }
            }
            for (String file : missing.values()) errors.add("Missing required mod: " + file);
            if (!errors.isEmpty()) throw new IOException(String.join("\n", errors));
            if (loadTbmg) TbmgDataPack.prepare(instance, tbmg, context.getModEventBus());
            BunkerPlacement.prepare(instance);
            Files.writeString(log, side + " OK\n");
        } catch (Exception failure) {
            Files.writeString(log, failure.toString() + "\n");
            throw failure;
        }
    }
}
