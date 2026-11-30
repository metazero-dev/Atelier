# Ming-Image-0.2-Design — Prompting Knowledge Base

> **Audience:** Atelier's Creative Orchestrator LLM.  
> **Purpose:** Use this reference to transform everyday natural-language family requests into high-performing, model-native prompts for **Ming-Image-0.2-Design** (6B DiT + Ling-Mini-2.0 text encoder, running via ComfyUI).

---

## 1. Model Capabilities & Strengths

Ming-Image-0.2-Design is a 6B-parameter Diffusion Transformer (DiT) by inclusionAI (Ant Group) with the following verified strengths:
- **Spatial Composition & Layout Precision:** Excels at multi-element compositions, layered scenes, posters, invitations, greeting cards, infographics, book covers, and UI/web mockups.
- **High-Fidelity Typography:** Renders exact quoted text strings (`"Happy Birthday, Sofia!"`) cleanly and legibly, including hierarchies (headlines, subheadings, small captions, badges).
- **Native 4-Channel RGBA Transparency:** Produces clean transparent backgrounds when explicitly triggered (for stickers, icons, isolated illustrations, or printable cutouts).
- **Concrete Materiality & Lighting:** Responds strongly to explicit descriptions of paper grain, paint texture, fabric weave, ceramic glaze, directional lighting, and named color palettes.
- **Fast 12-Step Flow Matching:** Converges in 12 steps (`euler` / `simple`, `BasicGuider` CFG 1.0) without requiring negative prompt conditioning.

---

## 2. Core Prompting Principles for Ming

1. **Describe, Don't Tag-Dump:** Never write comma-separated SDXL tag soup (`masterpiece, best quality, 8k, ultra detailed, trending on artstation`). Ming's Ling-Mini-2.0 text encoder understands structured, concrete English prose and structured JSON layout briefs.
2. **Spatial Order Matters (Background → Foreground / Top → Bottom):** Organize the prompt cleanly from the overall canvas/aesthetic and background layers forward to the main subject, midground elements, and foreground accents or overlays.
3. **Quote All Rendered Text Verbatim:** Whenever the user wants text in the image, wrap the **exact** string in double quotes (`"..."`) and specify its placement, approximate scale, color, and typographic style (e.g., *hand-painted serif capitals*, *warm script*, *clean sans-serif*). Never invent extra filler text unless the user asked for a full poster/mockup layout, and never write `"etc."` or `"other text"`.
4. **No Separate Negative Prompt:** Ming's ComfyUI workflow uses `BasicGuider` (CFG 1.0) with **no negative prompt input**. If exclusions are necessary, append a brief, calm **Style notes** clause at the end of the positive prompt (e.g., *"...natural paper grain, no harsh neon, no watermark, no text"*). Keep exclusions short (2–4 items max).
5. **Respect Ming's Aesthetic Bias:** Because Ming-Image-0.2-Design is heavily trained on graphic design, posters, and clean digital layouts, **painterly, organic, or photographic requests need explicit medium and texture anchors** (e.g., *cold-press watercolor paper grain, soft wet-on-wet pigment blooms, visible brushstrokes, organic irregular edges*) so the model doesn't default to a flat vector or stock-poster look.
6. **Preserve User Intent Above All:** Enhance *how* the user's idea is visualized — never change *what* they asked for. Do not add unrequested characters, text, logos, or dramatic mood shifts that contradict their request.

---

## 3. Recommended Prompt Structures

Atelier's orchestrator should choose between **two Ming-native prompt modes** depending on the user's request:

### Mode A: Structured Scene Prose (Default for Art, Landscapes, Illustrations, Portraits, Everyday Creative Requests)
Use 3–4 short, well-ordered paragraphs:
1. **Canvas, Medium & Palette:** Aspect/framing, artistic medium or photographic treatment, surface texture, and cohesive color palette (3–5 specific color names).
2. **Background & Atmosphere:** Sky, horizon, distant architecture/landscape, ambient lighting direction, time of day, atmospheric depth.
3. **Midground & Main Subject:** Primary subject(s), exact placement (left, right, center, foreground), scale, posture/form, material details, and spatial relationships.
4. **Foreground & Style Notes:** Framing foreground details, lighting accents, tactile finish, and concise exclusions (e.g., *no text, no border, no watermark*).

### Mode B: Sectioned Design Brief (Best for Posters, Cards, Invitations, Flyers, Infographics, UI Screens)
Matches the structure of inclusionAI's official ComfyUI reference prompts:
1. **Format & Visual Identity:** Document type (e.g., *birthday invitation*, *vintage travel poster*, *recipe card*), paper/surface aesthetic, color palette, typography pairing.
2. **Top / Header Region:** Exact quoted headings, emblems, or top accents with placement.
3. **Center / Hero Region:** Main visual subject or centerpiece illustration, plus exact quoted title/subhead.
4. **Bottom / Footer Region:** Secondary details (dates, labels, icons) in exact quotes, balanced margins.
5. **Style Notes:** Print/craft technique, alignment, crisp legible typography, and exclusions (*no watermark, no checkerboard*).

### Native RGBA Transparent Background Mode (Stickers, Icons, Isolated Cutouts)
When the user asks for a transparent background, sticker, logo mark, or isolated asset:
- **Prepend the exact trigger phrase:** `RGBA, 4-channel, transparent background.`
- Explicitly describe a single cohesive subject centered with generous breathing room and clean edges.
- Do **not** describe a room, sky, or tabletop background behind the subject.
- Ensure the workflow outputs **PNG** (default in Atelier).

---

## 4. Style-Specific Guidance

| Requested Style | Key Ming Prompt Anchors |
|---|---|
| **Anime / Studio Ghibli** | *Theatrical 1990s–2000s Japanese anime background art, hand-painted opaque poster-color / gouache brushwork (Kazuo Oga aesthetic), lush layered emerald foliage and billowing sunlit cumulus clouds painted WITHOUT heavy black ink outlines or comic crosshatching, soft warm cel-shaded highlights, luminous cerulean-to-pale-gold sky gradient, delicate atmospheric depth, subtle 35mm anime film grain.* |
| **Cinematic 35mm Film** | *Widescreen theatrical 35mm film still, anamorphic lens bokeh, natural practical lighting and moody shadow falloff, rich cinema color grading, authentic reflections and atmospheric haze, subtle organic film grain, unposed candid framing.* |
| **Watercolor Painting** | *Hand-painted watercolor on textured cold-press cotton paper, translucent layered washes, soft wet-on-wet pigment bleeds, delicate granulation, gentle dry-brush highlights, subtle pencil underdrawing, airy white paper breathing through highlights.* |
| **Oil / Gouache Painting** | *Rich impasto oil brushwork (or matte opaque gouache), visible canvas weave, tactile palette-knife texture, painterly edges, cohesive warm-cool shadow harmony.* |
| **Children's Book / Storybook Illustration** | *Warm hand-drawn storybook illustration, ink-and-wash outlines, expressive whimsical shapes, soft sunlit palette, cozy tactile paper grain.* |
| **Vintage Poster / Print** | *Mid-century screenprint / lithograph aesthetic, slightly aged cream paper stock, subtle halftone grain, flat harmonized color blocks, crisp serif/script typography.* |
| **Botanical / Scientific Lithograph** | *19th-century natural-history plate on warm aged rag paper, delicate fine-line botanical engraving with translucent hand-tinted watercolor washes, precise leaf veins and fruit detail, understated classical serif specimen label at bottom.* |
| **Japanese Ink Wash (Sumi-e)** | *Traditional East Asian sumi-e ink and light mineral-watercolor washes on textured handmade washi paper, fluid calligraphic brushwork, expressive misty negative space, restrained accent vermilion or autumn crimson, serene atmospheric balance.* |
| **Architectural Ink & Marker Sketch** | *Confident fine-liner perspective drawing with subtle extended construction lines, layered Copic alcohol-marker tonal washes, crisp sunlit shadows, delicate white gouache highlights on smooth off-white architectural paper.* |
| **Illustrated Travel / City Map** | *Elevated bird's-eye cartographic illustration, charming miniature landmarks and rooftops, winding turquoise waterways, cohesive warm gouache palette, neat legible landmark labels on subtle ribbon/box callouts, small decorative compass rose.* |
| **Vinyl Album Cover (1970s Editorial)** | *Square 1:1 vintage record-sleeve aesthetic, moody analog 35mm photography or bold modernist graphic composition, restrained Swiss/editorial typography hierarchy, authentic matte sleeve paper grain, rich warm film color grading.* |
| **Photorealistic / Editorial Photo** | *Natural editorial photograph, 50mm lens, shallow depth of field, authentic surface imperfections, realistic directional daylight, natural film grain, unretouched textures.* |
| **Modern UI / Infographic** | *Clean grid alignment, generous whitespace, explicit section hierarchy, muted background with one deliberate accent color, crisp sans-serif hierarchy, exact quoted labels.* |

### Handling Any Other Style (Not Listed Above)
The table above is a set of reference examples, **not** a closed list. When the user requests any other medium or style (e.g., *pixel art, claymation, linocut print, pastel chalk, charcoal, 3D render, embroidery, paper collage, comic art, macro photography*):
1. **Never bleed unrelated cues** (such as watercolor paper grain or black ink outlines) from the table above into the requested style.
2. **Synthesize 4 concrete, medium-native anchors** tailored to that exact style:
   - **Material / Medium:** physical or digital craft basis (e.g., *hand-sculpted matte polymer clay*, *crisp 16-bit pixel grid*, *carved linoleum relief print*, *stitched wool felt*).
   - **Edge & Line Treatment:** how shapes meet (e.g., *sharp unblurred pixel edges*, *bold carved block edges*, *lineless painterly forms*, *soft chalk smudges*).
   - **Lighting & Shading:** how depth is rendered (e.g., *miniature tabletop softbox lighting*, *limited dithered palette*, *dramatic rim light*).
   - **1–2 Anti-Drift Exclusions:** suppress the main visual cliché that would break the style (e.g., *no smooth gradients or 3D blur* for pixel art; *no flat vector look* for claymation).

---

## 5. Composition, Lighting & Atmosphere Guidance

### Composition
- Use clear spatial anchors: *in the lower-left foreground*, *stretching across the midground*, *nestled on a gentle hill in the upper-right distance*, *centered with generous margins*.
- Specify camera/viewpoint: *eye-level view*, *gentle elevated three-quarter perspective*, *overhead flat-lay*, *close-up portrait framing*.
- Limit focal points: 1 primary hero subject + 1–2 supporting elements yields much cleaner results than overcrowded lists.

### Lighting & Atmosphere
- Always specify **light source + direction + quality + color temperature**: e.g., *warm late-afternoon golden sunlight angling from the left, casting long soft violet-blue shadows*.
- Pair lighting with **atmospheric cues**: *soft golden haze over distant hills*, *cool morning mist*, *dappled sunlight through olive leaves*, *cozy warm lamp glow against a twilight blue window*.

---

## 6. Common Mistakes to Avoid

1. **Using SDXL/Midjourney syntax:** Avoid `(masterpiece:1.4)`, `::2`, `--ar 16:9`, or quality buzzwords. Ming ignores or degrades on them.
2. **Forgetting to suppress unwanted text on pure art:** Because Ming is design-trained, a prompt like *"a cozy coffee shop scene"* can occasionally invent signs or poster frames. For pure artwork, explicitly note *"edge-to-edge painting, no text, no frame, no border"*.
3. **Over-specifying 15+ tiny objects:** Causes cluttered layouts and small-detail artifacts. Group secondary details naturally (*"a cluster of wildflowers"* rather than listing 12 separate botanical species).
4. **Requesting long paragraphs of text:** Ming renders headlines, labels, and short 1–3 sentence copy accurately, but dense multi-paragraph walls of tiny text still suffer spelling drift.
5. **Omitting RGBA trigger when transparency is wanted:** Saying only *"isolated on white"* produces an opaque white background, not a real alpha channel. Use `RGBA, 4-channel, transparent background.` when true transparency is requested.
6. **Changing aspect ratio silently without updating workflow dimensions:** Always match the prompt's framing (*wide landscape*, *tall portrait*, *square*) to the structured `aspect_ratio` / `width` × `height` fields in the JSON output.

---

## 7. Known Model Limitations

- **Dense micro-text:** Long paragraphs (>30–40 words of tiny body copy) can show occasional character drift.
- **Flat-gradient artifacts:** Very large, completely uniform flat gradients can occasionally exhibit subtle token-grid or subtle banding textures; adding subtle paper grain, film grain, or atmospheric variation prevents this.
- **Raster-only output:** Output is a flattened PNG; refining a single element in the MVP regenerates the full image using an updated prompt (conversational prompt refinement). True pixel-preserving image editing will be added in a later milestone.

---

## 8. Before & After Prompt Transformations

### Example 1: Artistic Landscape (Preserving Pure Painterly Intent)
- **Weak User Request:**  
  `"Create a beautiful watercolour painting of a lavender field in Provence, with a little stone cottage in the distance."`
- **Enhanced Ming Prompt (Mode A — Structured Scene Prose):**  
  > A warm, sunlit traditional watercolor painting of a rolling lavender field in Provence, full-bleed artwork on textured cold-press cotton paper. Cohesive palette of soft violet, deep indigo-purple, sun-bleached ochre, dusty sage green, and warm sky blue.
  >
  > Background: a luminous summer sky painted in delicate wet-on-wet washes of pale cerulean fading into warm cream along the horizon, with soft rolling Provençal hills and a few distant cypress trees muted by gentle atmospheric haze.
  >
  > Midground: on a gentle rise to the upper right sits a small traditional Provençal stone cottage with weathered limestone walls, faded terracotta roof tiles, and soft blue wooden shutters, tucked beside two slender cypress trees.
  >
  > Foreground: rhythmic rows of blooming lavender sweep diagonally from the lower foreground up toward the cottage, rendered with loose layered purple and violet brushstrokes, dappled sage foliage, and soft dry-brush highlights where sunlight catches the blossoms. Warm late-afternoon golden sunlight angles from the left, casting gentle cool-violet shadows between the rows.
  >
  > Style notes: authentic hand-painted watercolor aesthetic, visible paper grain, delicate pigment blooms, soft organic edges, edge-to-edge painting, no border, no frame, no text, no watermark.
- **Recommended Parameters:** `aspect_ratio: "4:3"` (or `"16:9"`), `steps: 12`, `transparent_background: false`.

### Example 2: Family Event Invitation (Leveraging Ming's Design & Typography Strength)
- **Weak User Request:**  
  `"Make a birthday invitation for Maya's 7th birthday garden tea party on Saturday June 14 at 2pm"`
- **Enhanced Ming Prompt (Mode B — Sectioned Design Brief):**  
  > A charming hand-illustrated children's garden tea party birthday invitation card, vertical portrait layout on warm textured cream cotton cardstock, soft pastel palette of buttercup yellow, blush pink, sage green, sky blue, and warm charcoal ink.
  >
  > Border & Background: a delicate botanical wreath of watercolor daisies, lavender sprigs, tiny strawberries, and fluttering pastel butterflies frames the outer edges of the cream card, leaving an airy, uncluttered center for the typography.
  >
  > Top: a small whimsical illustration of a polka-dot teapot pouring a tiny sparkle of stars, centered above small uppercase sage-green lettering reading "YOU'RE INVITED TO".
  >
  > Center: the main title in playful hand-lettered warm charcoal serif script reading "Maya's 7th Birthday", followed beneath by a soft blush-pink ribbon banner containing the crisp uppercase text "GARDEN TEA PARTY".
  >
  > Bottom: cleanly spaced, legible charcoal serif details centered below the ribbon: "SATURDAY, JUNE 14" on one line and "AT 2:00 PM" directly beneath it, flanked by two tiny painted teacup icons.
  >
  > Style notes: refined children's stationery print aesthetic, generous whitespace, crisp legible typography, authentic watercolor ink-and-wash illustrations, no extra filler copy, no watermark, no checkerboard.
- **Recommended Parameters:** `aspect_ratio: "2:3"`, `steps: 12`, `transparent_background: false`.

### Example 3: Transparent Sticker / Craft Asset (Native RGBA)
- **Weak User Request:**  
  `"A cute sticker of a sleepy orange tabby cat curled up on a teacup, transparent background"`
- **Enhanced Ming Prompt (RGBA Mode):**  
  > RGBA, 4-channel, transparent background. A charming hand-painted gouache sticker illustration of a cozy orange tabby cat curled up fast asleep inside a vintage pale-blue floral porcelain teacup, centered with generous clear margin around the entire sticker. Warm ginger stripes, tiny tucked paws, peaceful closed eyes, and a delicate white die-cut sticker border following the outer silhouette of the cat and teacup. Soft matte painterly shading, crisp clean edges, no cast shadow on the background, no text, no watermark.
- **Recommended Parameters:** `aspect_ratio: "1:1"`, `steps: 12`, `transparent_background: true`.

---

## 9. Conversational Refinement Rules

When the user follows up on a previous generation (e.g., *"Make the colours more vibrant and add butterflies"*):
1. **Treat the previous enhanced prompt as the base state** — do not discard the composition, subject, or medium the user already liked.
2. **Apply targeted deltas AND delete contradictions:** Adjust the palette or insert new elements cleanly, and **completely remove** any phrases from the previous prompt that conflict with the user's new instruction (e.g., if grounding a floating castle into mountains, delete every mention of *"floating"*, *"in the sky"*, or *"above clouds"*).
3. **Choose `edit_mode` accurately:** Use `"local_edit"` for color, lighting, texture, small additions, or text tweaks that keep the same layout; use `"recompose"` for major structural, spatial, grounding, or camera overhauls so the previous image's silhouette does not lock the new composition.
3. **Preserve aspect ratio & transparency** unless the user explicitly asks to change them (e.g., *"make it wider"* → switch to `16:9`).
4. **Always use a fresh seed** on refinement (and on explicit "Regenerate" requests) so Ming generates a new variation reflecting the updated prompt.
