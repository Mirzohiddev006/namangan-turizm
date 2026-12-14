import { cn } from "@/shared/lib/cn";
export const Skeleton = ({ className, ...p }: React.ComponentProps<"div">) => (
  <div className={cn("animate-pulse rounded-xl bg-surface-2", className)} {...p} />
);
