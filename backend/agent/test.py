import asyncio
import json
from pathlib import Path
from backend.agent.nodes import synthesize_node, structure_node

OCR_CACHE = Path("D:/Dev/VinaAGM/.cache/FPT_2025_ocr.md")
RESULT_OUT = Path("D:/Dev/VinaAGM/.cache/phase5_result.json")

async def main():
    if not OCR_CACHE.exists():
        print(f"ERROR: OCR cache not found at {OCR_CACHE} — run Phase 4 first")
        return

    ocr_markdown = OCR_CACHE.read_text(encoding="utf-8")
    print(f"OCR markdown loaded: {len(ocr_markdown)} chars")

    state = {"ticker": "FPT", "year": 2025, "ocr_markdown": ocr_markdown}

    # Phase 5a: Synthesize
    synth = await synthesize_node(state)
    print("synthesize_node →", synth.get("status"))

    # Phase 5b: Structure
    merged = {**state, **synth}
    struct = await structure_node(merged)
    print("structure_node →", struct.get("status"))

    final = struct.get("final_json")
    if final:
        RESULT_OUT.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"qa_sessions: {len(final.get('qa_sessions', []))}")
        print(f"overall_vibe: {final.get('overall_vibe')}")
        print(f"Result saved → {RESULT_OUT}")
    else:
        print("ERROR: no final_json produced")

if __name__ == "__main__":
    asyncio.run(main())
