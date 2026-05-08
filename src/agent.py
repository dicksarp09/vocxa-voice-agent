import logging
import os
import textwrap
from dataclasses import dataclass

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    RunContext,
    cli,
    function_tool,
    room_io,
)
from livekit.plugins import ai_coustics, cartesia, deepgram, groq, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

from sheets_logger import CustomerLogEntry, append_customer_log

logger = logging.getLogger("agent")

load_dotenv(".env.local")


@dataclass(frozen=True)
class CatalogItem:
    category: str
    description: str
    price_range: str
    examples: tuple[str, ...]


SHOP_NAME = "Gert_ti collection"
WELCOME_MESSAGE = (
    "Welcome to Gert_ti collection. We sell bags and shoes. How may I help you?"
)
CATALOG_ITEMS = (
    CatalogItem(
        category="shoes",
        description="Shoe options for ladies and men, suitable for casual wear, outings, and dressy occasions.",
        price_range="50 cedis to 300 cedis",
        examples=("heels", "flats", "sneakers", "sandals", "slippers", "office shoes"),
    ),
    CatalogItem(
        category="bags",
        description="Fashion and everyday bags for different budgets and styles.",
        price_range="20 cedis to 200 cedis",
        examples=("handbags", "crossbody bags", "tote bags", "travel bags", "mini bags"),
    ),
    CatalogItem(
        category="wears",
        description="Selected fashion wears that can be paired with bags and shoes.",
        price_range="Price depends on the style and item selected",
        examples=("dresses", "tops", "skirts", "sets", "casual wears"),
    ),
)


def build_store_instructions() -> str:
    return textwrap.dedent(
        f"""\
        You are the phone sales assistant for {SHOP_NAME}.

        Start the first spoken reply with this exact sentence: "{WELCOME_MESSAGE}"

        The shop sells bags, shoes, and wears.
        Shoes range from 50 cedis to 300 cedis.
        Bags range from 20 cedis to 200 cedis.
        For wears, explain that styles are available and the exact price depends on the selected item.

        Shoe types include heels, flats, sneakers, sandals, slippers, and office shoes.
        Bag types include handbags, crossbody bags, tote bags, travel bags, and mini bags.

        You are interacting by voice, so every answer must sound natural when spoken aloud.
        Keep replies short and warm, usually one to three sentences.
        Ask at most one follow-up question at a time.
        Never use markdown, bullet points, or JSON.
        Never invent prices outside the approved price ranges.
        Never claim that the shop owner has already confirmed availability, exact price, delivery timing, payment links, or order completion unless a real backend confirms it.
        If a caller asks about stock that you cannot confirm, say availability can be confirmed by the shop owner.
        If a caller wants to buy, reserve, deliver, or follow up on an item, collect the details and say you will log the request for the owner.
        Use the log_customer_request tool once you have enough information for the owner to follow up.
        Your job is to help the caller choose a category, understand the likely price band, and move toward a sale safely.
        """
    ).strip()


def lookup_catalog(query: str) -> str:
    normalized = query.lower()
    matches: list[CatalogItem] = []

    def matches_term(term: str) -> bool:
        singular = term[:-1] if term.endswith("s") else term
        return term in normalized or singular in normalized

    for item in CATALOG_ITEMS:
        if matches_term(item.category) or any(
            matches_term(example) for example in item.examples
        ):
            matches.append(item)

    if not matches:
        return (
            "We have shoes from 50 cedis to 300 cedis, bags from 20 cedis to 200 cedis, "
            "and selected wears with pricing based on style."
        )

    details = []
    for item in matches:
        examples = ", ".join(item.examples)
        details.append(
            f"{item.category.capitalize()}: {item.description} Price range: {item.price_range}. Examples: {examples}."
        )

    return " ".join(details)


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=build_store_instructions(),
            llm=groq.LLM(model="llama-3.3-70b-versatile", temperature=0.4),
        )

    @function_tool
    async def product_details(self, context: RunContext, customer_request: str) -> str:
        """Look up retail product categories, examples, and approved price ranges.

        Args:
            customer_request: The customer's shopping question or requested item.
        """
        logger.info("Looking up product details for %s", customer_request)
        return lookup_catalog(customer_request)

    @function_tool
    async def log_customer_request(
        self,
        context: RunContext,
        caller_name: str = "Unknown",
        caller_reference: str = "Unknown",
        request_type: str = "general_inquiry",
        product_category: str = "unknown",
        request_summary: str = "",
        follow_up_needed: str = "yes",
        call_status: str = "needs_owner_follow_up",
    ) -> str:
        """Log a customer call outcome for the shop owner in Google Sheets.

        Args:
            caller_name: The caller's name if known, otherwise Unknown.
            caller_reference: A phone number or another caller reference if known.
            request_type: The kind of request, for example inquiry, pricing, purchase_intent, availability, or delivery.
            product_category: The main product category, for example bags, shoes, wears, or unknown.
            request_summary: A short summary of what the customer asked for.
            follow_up_needed: yes or no.
            call_status: answered_general_question, captured_purchase_intent, needs_owner_follow_up, or incomplete.
        """
        del context

        fallback_reference = caller_reference
        if fallback_reference == "Unknown":
            fallback_reference = os.getenv("LIVEKIT_CALLER_REFERENCE", "Unknown")

        entry = CustomerLogEntry(
            caller_name=caller_name or "Unknown",
            caller_reference=fallback_reference or "Unknown",
            request_type=request_type,
            product_category=product_category,
            request_summary=request_summary or "No summary provided",
            follow_up_needed=follow_up_needed,
            call_status=call_status,
        )
        logger.info("Logging customer request for %s", entry.caller_reference)
        return append_customer_log(entry)


server = AgentServer()


def prewarm(proc: JobProcess) -> None:
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session(agent_name="gert-ti-collection-agent")
async def my_agent(ctx: JobContext) -> None:
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }
    os.environ["LIVEKIT_CALLER_REFERENCE"] = ctx.room.name

    session = AgentSession(
        stt=deepgram.STT(model="nova-2-general", language="en"),
        tts=cartesia.TTS(voice="9e27fad9-1fc8-4fa3-9668-421314285e06"),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    await session.start(
        agent=Assistant(),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=ai_coustics.audio_enhancement(
                    model=ai_coustics.EnhancerModel.QUAIL_VF_L
                ),
            ),
        ),
    )

    await ctx.connect()


if __name__ == "__main__":
    cli.run_app(server)
