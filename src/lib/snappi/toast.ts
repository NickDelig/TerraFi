import { toast } from "sonner";

export const comingSoon = (feature?: string) =>
  toast(feature ? `${feature}: Coming soon` : "Coming soon", {
    description: "This feature isn't available in the demo yet.",
  });
