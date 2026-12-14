import { Suspense, useEffect, useRef, useState, type ReactNode } from "react";
import { Skeleton } from "./skeleton";

/** Mounts children (and so loads their lazy chunks) only when they are about to scroll into view. */
export function OnView({ children, minHeight = 400 }: { children: ReactNode; minHeight?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [show, setShow] = useState(false);
  useEffect(() => {
    if (!ref.current || show) return;
    const io = new IntersectionObserver((e) => { if (e[0].isIntersecting) { setShow(true); io.disconnect(); } }, { rootMargin: "500px" });
    io.observe(ref.current);
    return () => io.disconnect();
  }, [show]);
  return (
    <div ref={ref} style={{ minHeight: show ? undefined : minHeight }}>
      {show && <Suspense fallback={<Skeleton style={{ height: minHeight }} className="w-full" />}>{children}</Suspense>}
    </div>
  );
}
