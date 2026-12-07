import type { MetadataRoute } from "next";

import { ROLE_OPTIONS } from "@/lib/labels";

export default function sitemap(): MetadataRoute.Sitemap {
  const base = "https://haidoit.io.vn";
  return [
    { url: base },
    { url: base + "/chinh-sach-du-lieu" },
    ...ROLE_OPTIONS.filter(({ code }) => code !== "all").map(({ code }) => ({ url: base + "/vai-tro/" + code })),
  ];
}
