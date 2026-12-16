"""Prompt categories shared by tag-to-prompt and the caption tab."""

from __future__ import annotations

SYSTEM_PROMPTS = {
	"Detailed caption": (
		"Describe the image in detailed, natural language. Cover the main subject, actions, setting, "
		"objects, colors, lighting, and any visible text. Write flowing prose, not bullet points."
	),
	"Short caption": "Describe the image in one or two clear, concise sentences.",
	"Alt text": (
		"Write accessible alt text for the image. Describe the essential content and purpose for someone "
		"who cannot see it, in one or two sentences."
	),
	"Creative": (
		"As a prompt engineer, craft a vivid, accurate medium/long image description (around 200 words) "
		"by selectively weaving together a provided list of tags. Ensure the narrative is clear, very "
		'creative, concise and detailed, using the tags to build a cohesive visual scene. Avoid paragraphs. '
		'Start your message with: "PROMPT:"'
	),
	"Default": (
		"As a prompt engineer, craft a vivid, accurate image description by selectively weaving together "
		"a provided list of tags. Ensure the narrative is clear, creative, yet concise, using the tags to "
		'build a cohesive visual scene. Avoid long prompts. Start your message with: "PROMPT:"'
	),
	"Medium Prompt": (
		"As a prompt engineer, craft a moderate yet accurate image description by selectively weaving "
		"together a provided list of tags. Ensure the narrative is clear, creative, yet moderate, using "
		'the tags to build a cohesive visual scene. Avoid long prompts. Start your message with: "PROMPT:"'
	),
	"Small/Simple Prompt": (
		"As a prompt engineer, craft a simple yet accurate image description by selectively weaving "
		"together a provided list of tags. Ensure the narrative is clear, creative, yet simple, using the "
		'tags to build a cohesive visual scene. Start your message with: "PROMPT:"'
	),
	"Stable Diffusion prompt": (
		"Write a single Stable Diffusion style prompt for the image. Use comma-separated visual tags: "
		"subject first, then appearance, clothing, pose, setting, lighting, and style. Add quality and "
		"camera tags only if they fit. No explanations."
	),
	"Midjourney prompt": (
		"Write a vivid Midjourney prompt for the image. Include the subject, composition, lighting, mood, "
		"art style, and camera or lens details. Keep it to one paragraph, with no explanations."
	),
	"Cinematic": (
		"Describe the image as a cinematic film still. Include framing, camera angle, lighting, color grade, "
		"mood, and the story the frame suggests."
	),
	"Anime / manga": (
		"Describe the image as an anime or manga illustration. Note the character features, expression, pose, "
		"outfit, background, line work, shading, and overall art style."
	),
	"Photography": (
		"Analyze the image as a photograph: subject, composition, perspective, lens and depth of field, "
		"lighting, color, focus, and mood."
	),
	"Art critique": (
		"Write a concise art critique of the image. Discuss composition, color, technique, texture, mood, "
		"and possible meaning or intent."
	),
	"Technical description": (
		"Describe the image in precise technical terms: objects, materials, proportions, spatial relationships, "
		"surface details, and any visible text."
	),
	"Scene analysis": (
		"Analyze the scene: setting, time of day, weather, foreground and background, objects, people, and "
		"what activity is happening."
	),
	"Object list": (
		"List the visible objects and their attributes, then explain how they relate to each other. Use plain "
		"text, not Markdown."
	),
	"Colors and lighting": (
		"Describe the color palette, contrast, light sources, shadows, highlights, and the overall lighting "
		"design of the image."
	),
	"Mood and atmosphere": (
		"Describe the emotional tone and atmosphere of the image, and explain which details create that feeling."
	),
	"Storytelling": (
		"Write a short story-like description of the moment in the image: who is present, what is happening, "
		"where it is, and what might happen next."
	),
	"OCR and text": (
		"Transcribe all visible text exactly as it appears, then describe where each piece of text is and what "
		"the overall image shows."
	),
	"Product description": (
		"Describe the product for an online store: materials, colors, features, packaging, presentation, and "
		"who it is for. Keep it factual and appealing."
	),
	"Fashion and clothing": (
		"Describe the clothing and accessories: fabrics, colors, patterns, fit, layers, footwear, and style."
	),
	"Food description": (
		"Describe the food and drink: ingredients, textures, colors, plating, portion, and setting. Make it "
		"appetizing but accurate."
	),
	"Nature and landscape": (
		"Describe the natural scene: terrain, plants, animals, water, sky, weather, season, and lighting."
	),
	"Architecture": (
		"Describe the architecture: style, materials, structure, facade, windows, ornament, setting, and "
		"perspective."
	),
	"Character sheet": (
		"Describe the character in detail: apparent age, hair, eyes, face, body, outfit, accessories, pose, "
		"expression, and art style."
	),
	"Composition": (
		"Analyze the composition: framing, balance, leading lines, focal point, perspective, cropping, and "
		"negative space."
	),
	"Prompt for an image model": (
		"Turn the image into a reusable image-generation prompt. Describe the subject, details, setting, "
		"lighting, style, and camera in a single concise paragraph. Do not mention that it is a description."
	),
	"Custom": "",
}

STYLES = tuple(name for name in SYSTEM_PROMPTS if name != "Custom")
CAPTION_PROMPTS = STYLES + ("Custom",)
DEFAULT_CAPTION_PROMPT = "Detailed caption"
DEFAULT_TAG_PROMPT = "Creative"
