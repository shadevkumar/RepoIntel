"use client";

import { useEffect, useRef, useState } from "react";
import type { MouseEvent } from "react";

const sections = [
  { id: "overview", label: "Overview" },
  { id: "architecture", label: "Architecture" },
  { id: "domains", label: "Domains" },
  { id: "flows", label: "Critical flows" },
  { id: "start-here", label: "Start here" },
] as const;

type SectionId = (typeof sections)[number]["id"];

const SECTION_MARKER_OFFSET = 76;
const SCROLL_KEYS = new Set([
  "ArrowDown",
  "ArrowUp",
  "End",
  "Home",
  "PageDown",
  "PageUp",
  " ",
]);

function replaceSectionHash(sectionId: SectionId) {
  window.history.replaceState(window.history.state, "", `#${sectionId}`);
}

export function SectionNavigator() {
  const [activeSection, setActiveSection] = useState<SectionId>("overview");
  const navigator = useRef<HTMLElement | null>(null);
  const pendingSection = useRef<SectionId | null>(null);

  useEffect(() => {
    const navigation = navigator.current;
    const activeLink = navigation?.querySelector<HTMLAnchorElement>(
      'a[aria-current="location"]',
    );
    if (
      !navigation ||
      !activeLink ||
      navigation.scrollWidth <= navigation.clientWidth
    ) {
      return;
    }

    navigation.scrollTo({
      left:
        activeLink.offsetLeft -
        (navigation.clientWidth - activeLink.clientWidth) / 2,
      behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches
        ? "auto"
        : "smooth",
    });
  }, [activeSection]);

  useEffect(() => {
    let animationFrame: number | null = null;

    function sectionFromHash(): SectionId | null {
      const id = window.location.hash.slice(1);
      return sections.find((section) => section.id === id)?.id ?? null;
    }

    function currentSection(): SectionId {
      if (
        window.scrollY + window.innerHeight >=
        document.documentElement.scrollHeight - 4
      ) {
        return sections.at(-1)?.id ?? "overview";
      }

      let current: SectionId = "overview";
      for (const section of sections) {
        const element = document.getElementById(section.id);
        if (
          !element ||
          element.getBoundingClientRect().top > SECTION_MARKER_OFFSET + 4
        ) {
          break;
        }
        current = section.id;
      }
      return current;
    }

    function updateFromScroll() {
      animationFrame = null;
      if (pendingSection.current) {
        const pendingElement = document.getElementById(pendingSection.current);
        const reachedPendingSection =
          pendingElement !== null &&
          Math.abs(
            pendingElement.getBoundingClientRect().top - SECTION_MARKER_OFFSET,
          ) <= 4;
        const reachedPageEnd =
          pendingSection.current === sections.at(-1)?.id &&
          window.scrollY + window.innerHeight >=
            document.documentElement.scrollHeight - 4;

        if (!reachedPendingSection && !reachedPageEnd) {
          return;
        }
        pendingSection.current = null;
      }

      const current = currentSection();
      setActiveSection((previous) =>
        previous === current ? previous : current,
      );
      if (window.location.hash !== `#${current}`) {
        replaceSectionHash(current);
      }
    }

    function scheduleUpdate() {
      if (animationFrame === null) {
        animationFrame = window.requestAnimationFrame(updateFromScroll);
      }
    }

    function cancelPendingNavigation() {
      if (pendingSection.current) {
        pendingSection.current = null;
        scheduleUpdate();
      }
    }

    function cancelPendingKeyboardNavigation(event: KeyboardEvent) {
      if (SCROLL_KEYS.has(event.key)) {
        cancelPendingNavigation();
      }
    }

    function restoreHashLocation() {
      const sectionId = sectionFromHash();
      if (!sectionId) {
        scheduleUpdate();
        return;
      }

      setActiveSection(sectionId);
      pendingSection.current = sectionId;
      document.getElementById(sectionId)?.scrollIntoView({
        behavior: "auto",
        block: "start",
      });
    }

    const initialFrame = window.requestAnimationFrame(restoreHashLocation);
    window.addEventListener("scroll", scheduleUpdate, { passive: true });
    window.addEventListener("popstate", restoreHashLocation);
    window.addEventListener("wheel", cancelPendingNavigation, {
      passive: true,
    });
    window.addEventListener("touchstart", cancelPendingNavigation, {
      passive: true,
    });
    window.addEventListener("keydown", cancelPendingKeyboardNavigation);

    return () => {
      window.cancelAnimationFrame(initialFrame);
      if (animationFrame !== null) {
        window.cancelAnimationFrame(animationFrame);
      }
      window.removeEventListener("scroll", scheduleUpdate);
      window.removeEventListener("popstate", restoreHashLocation);
      window.removeEventListener("wheel", cancelPendingNavigation);
      window.removeEventListener("touchstart", cancelPendingNavigation);
      window.removeEventListener("keydown", cancelPendingKeyboardNavigation);
    };
  }, []);

  function navigateToSection(
    event: MouseEvent<HTMLAnchorElement>,
    sectionId: SectionId,
  ) {
    event.preventDefault();
    const destination = document.getElementById(sectionId);
    if (!destination) {
      return;
    }

    if (window.location.hash !== `#${sectionId}`) {
      replaceSectionHash(sectionId);
    }
    setActiveSection(sectionId);
    pendingSection.current = sectionId;
    destination.scrollIntoView({
      behavior: "auto",
      block: "start",
    });
  }

  return (
    <nav
      className="understanding-nav"
      aria-label="Project understanding"
      ref={navigator}
    >
      {sections.map((section) => (
        <a
          className={activeSection === section.id ? "active" : undefined}
          href={`#${section.id}`}
          aria-current={activeSection === section.id ? "location" : undefined}
          key={section.id}
          onClick={(event) => navigateToSection(event, section.id)}
        >
          {section.label}
        </a>
      ))}
    </nav>
  );
}
