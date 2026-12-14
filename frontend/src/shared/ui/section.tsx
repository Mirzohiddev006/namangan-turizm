import type { ReactNode } from "react";
import { cn } from "@/shared/lib/cn";

export function Section({ id, title, sub, action, children, className }: { id?: string; title: string; sub?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section id={id} className={cn("mx-auto max-w-7xl px-5 py-12", className)}>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-3xl font-bold md:text-4xl">{title}</h2>
          {sub && <p className="mt-2 max-w-2xl text-mute">{sub}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

export function PageHead({ title, sub, children }: { title: string; sub?: string; children?: ReactNode }) {
  return (
    <div className="border-b border-line bg-gradient-to-b from-brand/10 to-transparent pb-8 pt-28">
      <div className="mx-auto max-w-7xl px-5">
        <h1 className="text-4xl font-bold md:text-5xl">{title}</h1>
        {sub && <p className="mt-3 max-w-2xl text-lg text-mute">{sub}</p>}
        {children && <div className="mt-5">{children}</div>}
      </div>
    </div>
  );
}

export const Empty = ({ title, text }: { title: string; text?: string }) => (
  <div className="rounded-2xl border border-dashed border-line p-10 text-center">
    <p className="font-display text-xl font-semibold">{title}</p>
    {text && <p className="mt-1 text-mute">{text}</p>}
  </div>
);
