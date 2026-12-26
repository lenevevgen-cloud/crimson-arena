import { useEffect, useState } from "react";
import { Skull } from "lucide-react";
import Hero from "./components/Hero";
import Roster from "./components/Roster";
import Bosses from "./components/Bosses";
import IconsSection from "./components/IconsSection";
import { ArtDirection, Footer } from "./components/Sections";
import { Marquee } from "./components/ui";
import { ALL } from "./data/enemies";

function Nav() {
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 40);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);

  return (
    <nav
      className={`fixed inset-x-0 top-0 z-[95] border-b transition-colors duration-300 ${
        scrolled ? "border-line bg-ink/85 backdrop-blur-md" : "border-transparent"
      }`}
    >
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
        <a href="#" className="group flex items-center gap-3">
          <span className="flex h-8 w-8 items-center justify-center bg-ember transition-transform group-hover:-translate-y-0.5">
            <Skull className="h-4 w-4 text-ink" strokeWidth={2.4} />
          </span>
          <span className="font-pixel text-[10px] tracking-widest text-bone">
            КОДЕКС <span className="text-ember">РОЯ</span>
          </span>
        </a>
        <div className="hidden items-center gap-7 font-pixel text-[8px] tracking-widest text-dim md:flex">
          <a href="#swarm" className="transition-colors hover:text-ember">РОЙ</a>
          <a href="#bosses" className="transition-colors hover:text-ember">ИСПОЛИНЫ</a>
          <a href="#icons" className="transition-colors hover:text-ember">ИКОНКИ</a>
          <a href="#style" className="transition-colors hover:text-ember">ЗАКОН</a>
        </div>
        <span className="border border-line bg-panel px-3 py-1.5 font-pixel text-[7px] tracking-widest text-gold">
          ПАРТИЯ 01
        </span>
      </div>
    </nav>
  );
}

export default function App() {
  return (
    <div className="crt vignette noise min-h-screen bg-ink text-bone">
      <Nav />
      <main>
        <Hero />
        <Marquee items={ALL.map((e) => `${e.name} · ${e.latin}`)} />
        <Roster />
        <Bosses />
        <IconsSection />
        <ArtDirection />
      </main>
      <Footer />
    </div>
  );
}
