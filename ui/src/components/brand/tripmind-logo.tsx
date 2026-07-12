import { Plane } from "lucide-react";

import { cn } from "@/lib/utils";

interface TripMindLogoProps {
  size?: "sm" | "lg";
  className?: string;
}

const sizes = {
  sm: "h-9 w-9 rounded-xl",
  lg: "h-16 w-16 rounded-2xl",
};

const iconSizes = {
  sm: "h-4 w-4",
  lg: "h-8 w-8",
};

export function TripMindLogo({ size = "lg", className }: TripMindLogoProps) {
  return (
    <div
      className={cn(
        "flex items-center justify-center bg-accent shadow-lg shadow-accent/25",
        sizes[size],
        className,
      )}
    >
      <Plane className={cn("text-white", iconSizes[size])} />
    </div>
  );
}
