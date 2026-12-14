import { useEffect, useState } from "react";
import { Link } from "react-router";
import { ArrowRight, MapPinned } from "lucide-react";
import BlurText from "@/shared/reactbits/BlurText";
import { heroPhotos } from "@/shared/lib/data";
import { Button } from "@/shared/ui/button";
import { Badge } from "@/shared/ui/badge";

export function Hero() {
  const photos = heroPhotos();
  const [i, setI] = useState(0);
  useEffect(() => {
    if (photos.length < 2) return;
    const t = setInterval(() => setI((x) => (x + 1) % photos.length), 6500);
    return () => clearInterval(t);
  }, [photos.length]);
  const cur = photos[i];

  return (
    <div className="relative isolate min-h-[88vh] overflow-hidden bg-[#06130f] text-white">
      {photos.map((p, k) => (
        <img key={p.slug} src={p.file} alt={p.caption_uz ?? p.title} fetchPriority={k === 0 ? "high" : "low"}
          className={`absolute inset-0 -z-30 size-full object-cover transition-opacity duration-[1800ms] ${k === i ? "opacity-100" : "opacity-0"}`}
          style={{ transform: k === i ? "scale(1.06)" : "scale(1)", transition: "opacity 1.8s ease, transform 9s ease-out" }} />
      ))}
      <div className="absolute inset-0 -z-20 bg-gradient-to-b from-[#06130f]/70 via-[#06130f]/35 to-[#06130f]" />
      <div className="aurora absolute inset-0 -z-10 overflow-hidden opacity-70 mix-blend-screen" aria-hidden>
        <span className="aurora-blob" style={{ left: "-10%", top: "-20%", background: "#14b8a6" }} />
        <span className="aurora-blob" style={{ right: "-5%", top: "-10%", background: "#fbbf24", animationDelay: "-6s" }} />
        <span className="aurora-blob" style={{ left: "30%", top: "20%", background: "#34d399", animationDelay: "-12s" }} />
      </div>

      <div className="mx-auto flex min-h-[88vh] max-w-7xl flex-col justify-center px-5 pb-40 pt-28">
        <Badge variant="glass" className="w-fit gap-2 px-3 py-1.5 text-sm"><MapPinned className="size-4" /> Namangan viloyati · 2025 ma'lumotlari</Badge>
        <h1 className="mt-5 max-w-4xl text-5xl font-extrabold leading-[1.02] md:text-7xl">
          <BlurText text="Namangan turizmi raqamlarda" delay={90} animateBy="words" direction="bottom" />
        </h1>
        <p className="mt-6 max-w-xl text-lg text-white/80 md:text-xl">
          Tumanlar bo'yicha joylashtirish, xonalar fondi va turistik joylar. Har bir raqamning manbasi ko'rsatilgan.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Button size="lg" asChild><Link to="/xarita">Xaritani ochish <ArrowRight /></Link></Button>
          <Button size="lg" variant="glass" asChild><Link to="/joylar">Turistik joylar</Link></Button>
        </div>
        {cur && (
          <p className="absolute bottom-44 right-5 hidden max-w-xs text-right text-xs text-white/60 md:block">
            {cur.caption_uz ?? cur.title} · © {cur.author ?? "muallif ko'rsatilmagan"}, {cur.license}
          </p>
        )}
      </div>
    </div>
  );
}
