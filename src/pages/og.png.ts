import type { APIRoute } from "astro";
import config from "@/config";
import { renderOgImage } from "@/utils/ogImage";

export const GET: APIRoute = () =>
  renderOgImage(
    config.site.description,
    config.site.title,
    new URL(config.site.url).hostname
  );
