"""Model recommendations. No calendar or downloaded file can opt into a paid service."""

from dataclasses import asdict, dataclass

CHECKED = "2026-12-28"
DEFAULT = "economy"
TTS_MODEL = "gpt-realtime-2.1-mini"
FLARE = "gpt-image-2.6-flare"
SUNBURST = "gpt-image-2.6-sunburst"


@dataclass(frozen=True)
class Selection:
    model: str
    effort: str | None
    image_model: str
    image_quality: str | None


PROFILES = {
    "economy": Selection("gpt-6.1-terra", "medium", FLARE, "low"),
    "balanced": Selection("gpt-6.2-sol", "medium", FLARE, "medium"),
    "quality": Selection("gpt-6.3-astra", "high", SUNBURST, "high"),
}
CHOICES = (*PROFILES, "auto")
LEVELS = ("low", "medium", "high", "xhigh", "max")


def selections():
    return {name: asdict(profile) for name, profile in PROFILES.items()}


def catalog():
    return {
        "checked": CHECKED,
        "chatgpt": {
            "first_cut": "GPT-6.3 Astra Medium where available",
            "alternative": "GPT-6.2 Sol High where available",
            "rough_outline": "GPT-6.3 Astra Light",
        },
        "api_default": DEFAULT,
        "api_presets": selections(),
        "auto": "quality for wide or long vertical videos, balanced for Shorts",
        "voice": {
            "local": "Kokoro or your recordings",
            "optional_paid": TTS_MODEL,
            "transport": "Realtime API, optional websockets client required",
            "review": "Listen to the complete take and check it against the script.",
            "speakers": ["marin", "cedar"],
        },
        "note": "Offline recommendations only. Confirm model access and pricing in your project. ChatGPT and API settings are independent.",
    }


def arguments(parser, *, writing=True, images=True):
    group = parser.add_argument_group("API models")
    group.add_argument(
        "--preset",
        choices=CHOICES,
        default=DEFAULT,
        help="Paid model choices only. Default economy. Auto uses quality for episodes and balanced for Shorts.",
    )
    if writing:
        group.add_argument("--model", help="Override the writing model")
        group.add_argument("--effort", choices=LEVELS, help="Override Responses API reasoning effort")
    if images:
        group.add_argument(
            "--image-model" if writing else "--model",
            dest="image_model",
            help="Override the illustration model",
        )
        group.add_argument("--image-quality", choices=LEVELS, help="Override Image API quality")


def select(args, layout):
    name = args.preset
    if name == "auto":
        name = "balanced" if layout == "short" else "quality"
    base = PROFILES[name]
    model = getattr(args, "model", None)
    image = getattr(args, "image_model", None)
    # An explicit model may not support the preset's optional parameters.
    return Selection(
        model or base.model,
        getattr(args, "effort", None) or (None if model else base.effort),
        image or base.image_model,
        getattr(args, "image_quality", None) or (None if image else base.image_quality),
    )
