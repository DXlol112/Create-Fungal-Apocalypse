package cfa;

import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraftforge.fml.ModList;

import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;

final class BunkerPlacement {
    private static final String STRUCTURE_SET =
            "data/underground_bunkers/worldgen/structure_set/minor_structures.json";

    private BunkerPlacement() {}

    static void prepare(Path instance) throws IOException {
        var mod = ModList.get().getModFileById("underground_bunkers");
        if (mod == null) {
            throw new IOException("Required Underground Bunkers mod is missing");
        }
        Path source = mod.getFile().findResource(STRUCTURE_SET.split("/"));
        Path target = instance.resolve("config/paxi/datapacks/cfa_bunkers").resolve(STRUCTURE_SET);
        JsonObject structureSet;
        try (var reader = Files.newBufferedReader(source)) {
            structureSet = JsonParser.parseReader(reader).getAsJsonObject();
        }
        var placement = structureSet.getAsJsonObject("placement");
        try (var settings = BunkerPlacement.class.getResourceAsStream("/cfa/bunker-placement.json")) {
            if (settings == null) {
                throw new IOException("CFA bunker placement settings are missing from cfa-validator");
            }
            var parameters = JsonParser.parseReader(new InputStreamReader(settings, StandardCharsets.UTF_8));
            parameters.getAsJsonObject().entrySet().forEach(entry -> placement.add(entry.getKey(), entry.getValue()));
        }

        String content = new GsonBuilder().setPrettyPrinting().create().toJson(structureSet) + "\n";
        Files.createDirectories(target.getParent());
        Path temporary = Files.createTempFile(target.getParent(), "cfa-bunkers-", ".tmp");
        try {
            Files.writeString(temporary, content);
            try {
                Files.move(temporary, target, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            } catch (AtomicMoveNotSupportedException unsupported) {
                Files.move(temporary, target, StandardCopyOption.REPLACE_EXISTING);
            }
        } finally {
            Files.deleteIfExists(temporary);
        }
    }
}
