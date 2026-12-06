package cfa;

import com.google.gson.JsonObject;
import com.mojang.logging.LogUtils;
import net.minecraft.network.chat.Component;
import net.minecraft.server.packs.FilePackResources;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;
import net.minecraftforge.event.AddPackFindersEvent;
import net.minecraftforge.eventbus.api.IEventBus;

import javax.net.ssl.HttpsURLConnection;
import java.io.IOException;
import java.net.URI;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.NoSuchAlgorithmException;

final class TbmgDataPack {
    private static final String CDN = "https://cdn.modrinth.com/data/nTbQKr0v/versions/";
    private static final int MAX_BYTES = 1024 * 1024;
    private static final String TITLE = "The Biomass Must Grow";

    static void prepare(Path instance, JsonObject pin, IEventBus modBus) throws IOException, NoSuchAlgorithmException {
        Path cache = instance.resolve("config/cfa/downloads/TBMG.jar");
        String checksum = pin.get("sha256").getAsString();
        if (!Files.isRegularFile(cache) || !PackGuard.sha256(cache).equals(checksum)) {
            String url = pin.get("url").getAsString();
            if (!url.startsWith(CDN) || !url.substring(CDN.length()).matches("[A-Za-z0-9]+/TBMG\\.jar")) {
                throw new IOException("Invalid Modrinth URL for TBMG: " + url);
            }
            LogUtils.getLogger().info("CFA: Downloading {} from Modrinth", TITLE);
            try {
                download(URI.create(url), cache, checksum);
            } catch (IOException firstFailure) {
                try {
                    download(URI.create(url), cache, checksum);
                } catch (IOException failure) {
                    failure.addSuppressed(firstFailure);
                    throw new IOException("CFA could not install TBMG from Modrinth. Check the connection and restart Minecraft. "
                            + failure.getMessage(), failure);
                }
            }
        }

        Pack pack = Pack.m_245429_("mod:tbmg", Component.m_237113_(TITLE), true,
                id -> new FilePackResources(id, cache.toFile(), true),
                PackType.SERVER_DATA, Pack.Position.TOP, PackSource.f_10528_);
        if (pack == null) throw new IOException("CFA could not read the TBMG data pack metadata: " + cache);
        modBus.addListener((AddPackFindersEvent event) -> {
            if (event.getPackType() == PackType.SERVER_DATA) event.addRepositorySource(source -> source.accept(pack));
        });
    }

    private static void download(URI uri, Path cache, String checksum) throws IOException, NoSuchAlgorithmException {
        Files.createDirectories(cache.getParent());
        Path temp = Files.createTempFile(cache.getParent(), "tbmg-", ".part");
        try {
            var connection = (HttpsURLConnection) uri.toURL().openConnection();
            connection.setInstanceFollowRedirects(false);
            connection.setConnectTimeout(5000);
            connection.setReadTimeout(10000);
            connection.setRequestProperty("User-Agent", "Create-Fungal-Apocalypse");
            try {
                int status = connection.getResponseCode();
                if (status != 200) throw new IOException("Modrinth returned HTTP " + status);
                try (var stream = connection.getInputStream()) {
                    byte[] data = stream.readNBytes(MAX_BYTES + 1);
                    if (data.length > MAX_BYTES) throw new IOException("TBMG download exceeds the size limit");
                    Files.write(temp, data);
                }
            } finally {
                connection.disconnect();
            }
            if (!PackGuard.sha256(temp).equals(checksum)) throw new IOException("TBMG SHA-256 mismatch");
            try {
                Files.move(temp, cache, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            } catch (AtomicMoveNotSupportedException ignored) {
                Files.move(temp, cache, StandardCopyOption.REPLACE_EXISTING);
            }
        } finally {
            Files.deleteIfExists(temp);
        }
    }
}
