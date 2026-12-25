import type { APIRoute } from "astro";
import { getCollection } from "astro:content";
import config from "@/config";
import { getPostSlug } from "@/utils/getPostPaths";
import { renderOgImage } from "@/utils/ogImage";
import { postFilter } from "@/utils/postFilter";

export async function getStaticPaths() {
  if (!config.features.dynamicOgImage) return [];

  const posts = await getCollection("posts");

  return posts
    .filter(post => postFilter(post) && !post.data.ogImage)
    .map(post => ({
      params: { slug: getPostSlug(post.id, post.filePath) },
      props: post,
    }));
}

export const GET: APIRoute = ({ props }) =>
  renderOgImage(props.data.title, config.site.title, props.data.author);
