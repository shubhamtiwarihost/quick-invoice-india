import type { MetadataRoute } from "next";

export const dynamic = "force-static";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      // App screens (/pos/, /dashboard/, /admin/ ...) carry a noindex tag instead. They must
      // stay crawlable here, because Google cannot see noindex on a page it may not fetch.
      disallow: ["/api/"],
    },
    sitemap: "https://swiftgst.in/sitemap.xml",
  };
}
