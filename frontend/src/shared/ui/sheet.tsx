import * as DialogPrimitive from "@radix-ui/react-dialog";
import { X } from "lucide-react";
import { cn } from "@/shared/lib/cn";

export const Sheet = DialogPrimitive.Root;
export const SheetTrigger = DialogPrimitive.Trigger;
export const SheetClose = DialogPrimitive.Close;
export const SheetTitle = DialogPrimitive.Title;
export const SheetDescription = DialogPrimitive.Description;

export function SheetContent({ className, children, side = "right", ...p }: React.ComponentProps<typeof DialogPrimitive.Content> & { side?: "right" | "left" }) {
  return (
    <DialogPrimitive.Portal>
      <DialogPrimitive.Overlay className="fixed inset-0 z-[1000] bg-black/50 backdrop-blur-sm data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0" />
      <DialogPrimitive.Content
        className={cn(
          "fixed inset-y-0 z-[1001] flex w-[min(520px,100%)] flex-col gap-4 overflow-y-auto border-line bg-surface p-6 text-ink shadow-2xl duration-300 data-[state=open]:animate-in data-[state=closed]:animate-out",
          side === "right" ? "right-0 border-l data-[state=closed]:slide-out-to-right data-[state=open]:slide-in-from-right" : "left-0 border-r data-[state=closed]:slide-out-to-left data-[state=open]:slide-in-from-left",
          className,
        )}
        {...p}
      >
        {children}
        <DialogPrimitive.Close aria-label="Yopish" className="absolute right-4 top-4 rounded-lg p-2 text-mute hover:bg-surface-2 hover:text-ink">
          <X className="size-5" />
        </DialogPrimitive.Close>
      </DialogPrimitive.Content>
    </DialogPrimitive.Portal>
  );
}
