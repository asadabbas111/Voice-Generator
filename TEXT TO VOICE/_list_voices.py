import asyncio
import edge_tts

async def main():
    voices = await edge_tts.list_voices()
    for x in voices:
        loc = x.get("Locale", "")
        if loc.lower().startswith(("hi", "ur")):
            print(x["ShortName"], loc)

asyncio.run(main())
