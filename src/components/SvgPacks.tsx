import React from "react";
import * as simpleIcons from "simple-icons";

type SimpleIconData = {
  title: string;
  slug: string;
  hex: string;
  path: string;
};

/**
 * Render an authentic monochrome/brand-tinted vector logo from simple-icons (CC0)
 * without external CDN dependencies. Use "@phosphor-icons/react", "@tabler/icons-react",
 * "@heroicons/react", or "lucide-react" for crisp UI/duotone vector icons.
 */
export const BrandIconSvg: React.FC<{
  slug: string;
  size?: number;
  color?: string;
  style?: React.CSSProperties;
}> = ({ slug, size = 48, color, style }) => {
  const key = "si" + slug.charAt(0).toUpperCase() + slug.slice(1).toLowerCase();
  const icon = (simpleIcons as Record<string, SimpleIconData | undefined>)[key];
  if (!icon) return null;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill={color ?? `#${icon.hex}`}
      aria-label={icon.title}
      style={style}
    >
      <path d={icon.path} />
    </svg>
  );
};
