import { lazy } from "react";
import { Link } from "react-router";
import { ArrowRight } from "lucide-react";
import { Hero } from "@/widgets/home/Hero";
import { Kpis } from "@/widgets/home/Kpis";
import { PhotoMosaic } from "@/widgets/home/PhotoCard";
import { Section } from "@/shared/ui/section";
import { Button } from "@/shared/ui/button";
import { OnView } from "@/shared/ui/on-view";
import { PHOTOS } from "@/shared/lib/data";

const HomeMap = lazy(() => import("@/widgets/home/HomeMap"));
const Dynamics = lazy(() => import("@/widgets/charts/Dynamics").then((m) => ({ default: m.Dynamics })));

export function Home() {
  return (
    <>
      <Hero />
      <Kpis />
      <Section id="xarita" title="Hududlar xaritasi" sub="Ko'rsatkich va yilni tanlang; tumanga bossangiz, profili ochiladi."
        action={<Button variant="outline" asChild><Link to="/xarita">3D va to'liq ko'rinish <ArrowRight /></Link></Button>}>
        <OnView minHeight={620}><HomeMap /></OnView>
        <p className="mt-3 text-xs text-mute">Namangan shahri konturi uning ikki tumanisiz ko'rsatilgan: statistikada uchovi alohida qator. Chegaralar: © OpenStreetMap contributors.</p>
      </Section>
      <Section title="Yillar dinamikasi" sub="Viloyat darajasida: SIAT va namstat.">
        <OnView minHeight={620}><Dynamics /></OnView>
        <p className="mt-3 text-xs text-mute">SIAT o'tgan yillarni qayta ko'rib chiqqan, shu sabab namstat raqamlaridan farq qilishi mumkin.</p>
      </Section>
      {PHOTOS.length >= 3 && (
        <Section title="Namangan ko'zi bilan" sub="Erkin litsenziyali fotosuratlar (Wikimedia Commons)."
          action={<Button variant="outline" asChild><Link to="/joylar">Barcha joylar <ArrowRight /></Link></Button>}>
          <PhotoMosaic />
        </Section>
      )}
    </>
  );
}
