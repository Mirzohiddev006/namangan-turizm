import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router";
import { Menu, Moon, Sun, Diamond } from "lucide-react";
import { Button } from "@/shared/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger, SheetDescription } from "@/shared/ui/sheet";
import { useTheme } from "@/shared/lib/stores";
import { cn } from "@/shared/lib/cn";

export const NAV = [
  { to: "/xarita", label: "Xarita" },
  { to: "/tumanlar", label: "Tumanlar" },
  { to: "/xonalar", label: "Xonalar fondi" },
  { to: "/joylar", label: "Joylar" },
  { to: "/taqqoslash", label: "Taqqoslash" },
  { to: "/mehmonxonalar", label: "Mehmonxonalar" },
  { to: "/manbalar", label: "Manbalar" },
];

function Header() {
  const { dark, toggle } = useTheme();
  const { pathname } = useLocation();
  const [scrolled, setScrolled] = useState(false);
  const overHero = (pathname === "/" || pathname.startsWith("/tumanlar/")) && !scrolled;
  useEffect(() => {
    const f = () => setScrolled(window.scrollY > 24);
    f(); window.addEventListener("scroll", f, { passive: true });
    return () => window.removeEventListener("scroll", f);
  }, []);
  return (
    <header className={cn("fixed inset-x-0 top-0 z-50 transition-all", overHero ? "bg-transparent" : "glass border-x-0 border-t-0 shadow-sm")}>
      <div className="mx-auto flex h-16 max-w-7xl items-center gap-4 px-5">
        <Link to="/" className={cn("flex items-center gap-2.5 font-display text-lg font-bold", overHero ? "text-white" : "text-ink")}>
          <span className="grid size-8 place-items-center rounded-xl bg-brand text-brand-ink"><Diamond className="size-4 fill-current" /></span>
          Namangan turizmi
        </Link>
        <nav className="ml-4 hidden flex-1 items-center gap-0.5 lg:flex" aria-label="Asosiy">
          {NAV.map((n) => (
            <NavLink key={n.to} to={n.to}
              className={({ isActive }) => cn("rounded-lg px-3 py-2 text-sm font-semibold transition-colors", overHero ? "text-white/80 hover:bg-white/10 hover:text-white" : "text-mute hover:bg-surface-2 hover:text-ink", isActive && (overHero ? "bg-white/15 text-white" : "bg-brand/10 text-brand"))}>
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-2 lg:ml-0">
          <Button variant={overHero ? "glass" : "outline"} size="icon" onClick={toggle} aria-label={dark ? "Yorug' rejim" : "Qorong'u rejim"}>
            {dark ? <Sun /> : <Moon />}
          </Button>
          <Sheet>
            <SheetTrigger asChild>
              <Button variant={overHero ? "glass" : "outline"} size="icon" className="lg:hidden" aria-label="Menyu"><Menu /></Button>
            </SheetTrigger>
            <SheetContent>
              <SheetTitle className="font-display text-xl font-bold">Namangan turizmi</SheetTitle>
              <SheetDescription className="sr-only">Sahifalar</SheetDescription>
              <nav className="flex flex-col gap-1">
                {NAV.map((n) => (
                  <NavLink key={n.to} to={n.to} className={({ isActive }) => cn("rounded-xl px-4 py-3 text-base font-semibold", isActive ? "bg-brand/10 text-brand" : "hover:bg-surface-2")}>{n.label}</NavLink>
                ))}
              </nav>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </header>
  );
}

export function Layout() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  return (
    <div className="min-h-dvh">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[100] focus:rounded-lg focus:bg-brand focus:px-4 focus:py-2 focus:text-brand-ink">Asosiy mazmunga o'tish</a>
      <Header />
      <main id="main"><Outlet /></main>
      <Footer />
    </div>
  );
}

function Footer() {
  return (
    <footer className="mt-24 border-t border-line bg-surface">
      <div className="mx-auto grid max-w-7xl gap-8 px-5 py-12 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <p className="font-display text-xl font-bold">Namangan turizmi</p>
          <p className="mt-2 max-w-sm text-sm text-mute">Viloyat turizmi bo'yicha rasmiy statistika va ochiq ma'lumotlar. Har bir raqam manbasi bilan.</p>
        </div>
        <div className="text-sm">
          <p className="mb-2 font-semibold">Sahifalar</p>
          <ul className="space-y-1.5 text-mute">{NAV.slice(0, 4).map((n) => <li key={n.to}><Link className="hover:text-brand" to={n.to}>{n.label}</Link></li>)}</ul>
        </div>
        <div className="text-sm">
          <p className="mb-2 font-semibold">Manbalar</p>
          <ul className="space-y-1.5 text-mute">
            <li>namstat.uz · stat.uz (SIAT)</li>
            <li>© <a className="underline hover:text-brand" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap contributors</a></li>
            <li>Vikipediya (CC BY-SA) · Wikimedia Commons</li>
            <li><Link className="underline hover:text-brand" to="/manbalar">Metodologiya va rasm mualliflari</Link></li>
          </ul>
        </div>
      </div>
    </footer>
  );
}
