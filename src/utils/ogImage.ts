import { readFile } from "node:fs/promises";
import { join } from "node:path";
import satori from "satori";
import sharp from "sharp";

const FONT_DIR = "node_modules/@fontsource/mona-sans/files";
const BARS = [
  6, 14, 26, 18, 40, 58, 34, 22, 48, 72, 54, 30, 16, 38, 62, 44, 24, 12, 28, 50,
  36, 20, 10, 18, 32, 22, 12, 6,
];

const loadFont = (name: string) =>
  readFile(join(process.cwd(), FONT_DIR, name));
const fonts = Promise.all([
  loadFont("mona-sans-latin-400-normal.woff"),
  loadFont("mona-sans-latin-600-normal.woff"),
]);

const box = (style: Record<string, unknown>, children?: unknown) => ({
  key: null,
  type: "div",
  props: { style: { display: "flex", ...style }, children },
});

/** 1200x630 PNG in the profile's colours. Reads the font files from node_modules. */
export async function renderOgImage(title: string, footer: string, by: string) {
  const [regular, bold] = await fonts;

  const svg = await satori(
    box(
      {
        width: "100%",
        height: "100%",
        boxSizing: "border-box",
        padding: 72,
        flexDirection: "column",
        justifyContent: "space-between",
        background: "#131119",
        color: "#ffffff",
        fontFamily: "Mona Sans",
      },
      [
        box(
          {
            fontSize: title.length > 40 ? 66 : 80,
            fontWeight: 600,
            lineHeight: 1.15,
            letterSpacing: "-0.02em",
            maxWidth: 1056,
          },
          title
        ),
        box({ flexDirection: "column", gap: 36 }, [
          box(
            { alignItems: "center", height: 76, gap: 12 },
            BARS.map((height, i) =>
              box({
                width: 12,
                height,
                background: i >= BARS.length - 7 ? "#6fe3c8" : "#ffd23f",
              })
            )
          ),
          box(
            {
              justifyContent: "space-between",
              fontSize: 30,
              color: "#aaa3ba",
            },
            [box({}, footer), box({}, by)]
          ),
        ]),
      ]
    ),
    {
      width: 1200,
      height: 630,
      fonts: [
        { name: "Mona Sans", data: regular, weight: 400, style: "normal" },
        { name: "Mona Sans", data: bold, weight: 600, style: "normal" },
      ],
    }
  );

  const png = await sharp(Buffer.from(svg)).png().toBuffer();
  return new Response(new Uint8Array(png), {
    headers: { "Content-Type": "image/png" },
  });
}
