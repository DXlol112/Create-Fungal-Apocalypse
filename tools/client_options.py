"""Read and write Minecraft client options in their key:value format."""

VOICE_BINDINGS = ("voice_chat", "voicechat", "push_to_talk", "mute_microphone", "whisper")


def read_options(path):
    options = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition(":")
            if separator:
                options[key] = value
    return options


def write_options(path, options):
    path.write_text("".join(f"{key}:{value}\n" for key, value in options.items()), encoding="utf-8")


def without_voice_bindings(options):
    return {key: value for key, value in options.items()
            if not (key.startswith("key_key.") and any(term in key for term in VOICE_BINDINGS))}
