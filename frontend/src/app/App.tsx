import { lazy, Suspense } from "react";
import { BrowserRouter, Route, Routes, useHref, useNavigate } from "react-router";
import { HeroUIProvider } from "@heroui/system";
import { Layout } from "@/widgets/layout/Layout";
import { Home } from "@/pages/Home";
import { Skeleton } from "@/shared/ui/skeleton";

const MapPage = lazy(() => import("@/pages/MapPage"));
const Districts = lazy(() => import("@/pages/Districts"));
const District = lazy(() => import("@/pages/District"));
const Rooms = lazy(() => import("@/pages/Rooms"));
const Places = lazy(() => import("@/pages/Places"));
const Compare = lazy(() => import("@/pages/Compare"));
const Hotels = lazy(() => import("@/pages/Hotels"));
const Sources = lazy(() => import("@/pages/Sources"));

const Fallback = () => (
  <div className="mx-auto max-w-6xl space-y-4 px-5 py-24">
    <Skeleton className="h-10 w-72" /><Skeleton className="h-96 w-full" />
  </div>
);

function Shell() {
  const navigate = useNavigate();
  return (
    <HeroUIProvider navigate={navigate} useHref={useHref} locale="uz-UZ">
      <Suspense fallback={<Fallback />}>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="xarita" element={<MapPage />} />
            <Route path="tumanlar" element={<Districts />} />
            <Route path="tumanlar/:slug" element={<District />} />
            <Route path="xonalar" element={<Rooms />} />
            <Route path="joylar" element={<Places />} />
            <Route path="taqqoslash" element={<Compare />} />
            <Route path="mehmonxonalar" element={<Hotels />} />
            <Route path="manbalar" element={<Sources />} />
            <Route path="*" element={<Home />} />
          </Route>
        </Routes>
      </Suspense>
    </HeroUIProvider>
  );
}

export const App = () => (
  <BrowserRouter>
    <Shell />
  </BrowserRouter>
);
