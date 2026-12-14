import { heroui } from "@heroui/react";

export default heroui({
  themes: {
    light: {
      colors: {
        background: "#f4f7f6",
        foreground: "#0b1f1c",
        primary: { DEFAULT: "#0a7c6e", foreground: "#ffffff" },
        focus: "#0a7c6e",
      },
    },
    dark: {
      colors: {
        background: "#07120f",
        foreground: "#e9f3f0",
        content1: "#0e1b18",
        content2: "#13241f",
        primary: { DEFAULT: "#2dd4bf", foreground: "#04130f" },
        focus: "#2dd4bf",
      },
    },
  },
});
