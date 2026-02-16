"""CLI entry point for the course catalogue parsing agent."""

from __future__ import annotations

import asyncio
import json
import sys

from agent.graph import graph
from agent.tools.browser import close_browser


async def run(url: str) -> None:
    """Run the agent against a catalogue URL and print structured output."""
    print(f"\n🔍 Parsing course catalogue: {url}\n")
    print("=" * 60)

    try:
        result = await graph.ainvoke(
            {"messages": [("user", f"Parse all courses from: {url}")]},
            config={"recursion_limit": 80},
        )

        structured: dict | None = None

        # Extract the structured response from the agent result
        if "structured_response" in result:
            resp = result["structured_response"]
            if hasattr(resp, "model_dump"):
                structured = resp.model_dump()
            else:
                structured = resp

        if structured:
            print("\n✅ Parsing complete!\n")
            print(json.dumps(structured, indent=2, ensure_ascii=False))

            # Summary stats
            courses = structured.get("courses", [])
            print(f"\n📊 Total courses extracted: {len(courses)}")
            if structured.get("notes"):
                print(f"📝 Notes: {structured['notes']}")
        else:
            print("\n⚠️  Agent did not return a structured response.")
            print("Last messages:")
            for msg in result.get("messages", [])[-3:]:
                print(f"  [{msg.type}] {str(msg.content)[:200]}")

    except KeyboardInterrupt:
        print("\n\n🛑 Interrupted by user.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        raise
    finally:
        await close_browser()


def main() -> None:
    """Entry point — accepts URL as CLI arg or prompts for input."""
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = input("Enter course catalogue URL: ").strip()

    if not url:
        print("No URL provided. Exiting.")
        sys.exit(1)

    asyncio.run(run(url))


if __name__ == "__main__":
    main()
