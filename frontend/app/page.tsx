import { HeroBackdrop } from "@/components/HeroBackdrop";
import { PrismLogo } from "@/components/PrismLogo";
import { UrlScanInput } from "@/components/UrlScanInput";

export default function HomePage() {
  return (
    <>
      <HeroBackdrop />
      <main className="relative z-10 min-h-screen flex flex-col">
        <header className="px-8 py-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <PrismLogo size={32} />
            <span className="font-semibold tracking-tight text-lg">Prism</span>
          </div>
          <a
            href="https://github.com/Nio-33/Prism"
            target="_blank"
            rel="noreferrer"
            className="text-sm text-white/60 hover:text-white transition-colors"
          >
            Source on GitHub →
          </a>
        </header>

        <section className="flex-1 flex flex-col items-center justify-center px-8 -mt-16">
          <h1 className="text-5xl sm:text-6xl font-semibold tracking-tight text-center max-w-3xl">
            Refract every URL into its{" "}
            <span className="text-accent">full spectrum</span>.
          </h1>
          <p className="mt-6 text-lg text-white/60 text-center max-w-2xl">
            Open-source web posture monitoring. 25+ checks across security,
            performance, SEO, and infrastructure. One grade. One list of fixes.
          </p>
          <div className="mt-12 w-full flex justify-center">
            <UrlScanInput />
          </div>
        </section>

        <footer className="px-8 py-6 text-center text-sm text-white/30">
          MIT-licensed · An Oriverse Systems product · Self-host with{" "}
          <code className="font-mono text-white/50">docker compose up</code>
        </footer>
      </main>
    </>
  );
}
