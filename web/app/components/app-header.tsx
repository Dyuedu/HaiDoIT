"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { trialHref } from "./advisor/evaluation-trial";
import { ThemeToggle } from "./theme-toggle";

const NAV_ITEMS = [
  { label: "Bản đồ", href: "/" },
  { label: "Insights", href: "/insights" },
  { label: "Cố vấn", href: "/co-van" },
  { label: "Soi tin", href: "/soi-tin" },
];

export function AppHeader() {
  const pathname = usePathname();

  return (
    <header className="border-b border-border bg-header px-page">
      <div className="mx-auto flex max-w-content flex-wrap items-center justify-between gap-x-6 md:flex-nowrap">
        <Link
          href="/"
          className="flex min-h-target items-center gap-1 text-logo text-text transition-opacity hover:opacity-90"
        >
          <Image src="/brand/logo-mark.svg" alt="" width={28} height={28} priority className="mr-1" />
          <span>HẢI ĐỒ</span>
          <span className="text-primary">•</span>
          <span>IT</span>
        </Link>

        <div className="py-1 md:order-3">
          <ThemeToggle />
        </div>

        <nav
          aria-label="Điều hướng chính"
          className="order-3 flex w-full items-center gap-1 overflow-x-auto border-t border-border/50 md:order-2 md:w-auto md:flex-1 md:border-t-0"
        >
          {NAV_ITEMS.map((item) => {
            const isActive = pathname === item.href || (item.href === "/co-van" && pathname === "/ho-so-ky-nang");
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={(event) => {
                  if (!["/co-van", "/soi-tin"].includes(item.href)
                    || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey
                    || new URLSearchParams(window.location.search).get("mode") !== "eval") return;
                  event.preventDefault();
                  window.location.assign(trialHref(item.href, true));
                }}
                aria-current={isActive ? "page" : undefined}
                className={`flex h-11 shrink-0 items-center border-b-2 px-3 text-ui transition-colors hover:text-text md:h-nav ${
                  isActive ? "border-selected text-text" : "border-transparent text-text-muted"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
