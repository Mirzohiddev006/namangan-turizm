import * as ToggleGroupPrimitive from "@radix-ui/react-toggle-group";
import { cn } from "@/shared/lib/cn";

export const ToggleGroup = ({ className, ...p }: React.ComponentProps<typeof ToggleGroupPrimitive.Root>) => (
  <ToggleGroupPrimitive.Root className={cn("inline-flex rounded-xl border border-line bg-surface-2 p-1", className)} {...p} />
);
export const ToggleGroupItem = ({ className, ...p }: React.ComponentProps<typeof ToggleGroupPrimitive.Item>) => (
  <ToggleGroupPrimitive.Item
    className={cn("rounded-lg px-3 py-1.5 text-sm font-semibold text-mute transition-colors hover:text-ink data-[state=on]:bg-brand data-[state=on]:text-brand-ink", className)}
    {...p}
  />
);
