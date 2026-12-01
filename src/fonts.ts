import { continueRender, delayRender, staticFile } from "remotion";

let fontsLoaded = false;

export function ensureStudioFonts(): void {
  if (fontsLoaded || typeof document === "undefined") {
    return;
  }
  fontsLoaded = true;
  const handle = delayRender("Loading studio fonts");

  const faces = [
    new FontFace("BebasNeue", `url(${staticFile("shared/fonts/BebasNeue-Regular.ttf")})`, {
      weight: "400",
      style: "normal",
    }),
    new FontFace("Montserrat", `url(${staticFile("shared/fonts/Montserrat-Bold.ttf")})`, {
      weight: "700",
      style: "normal",
    }),
    new FontFace("Inter", `url(${staticFile("shared/fonts/Inter-Regular.ttf")})`, {
      weight: "400",
      style: "normal",
    }),
  ];

  Promise.all(faces.map((f) => f.load()))
    .then((loaded) => {
      loaded.forEach((f) => document.fonts.add(f));
      continueRender(handle);
    })
    .catch(() => {
      continueRender(handle);
    });
}
