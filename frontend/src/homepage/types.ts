export interface NavLinkItem {
  label: string;
  href: string;
  external?: boolean;
  icon?: string;
  children?: NavLinkItem[];
}

export interface MegaMenuGroup {
  heading: string;
  items: NavLinkItem[];
}

export interface HeroSlide {
  id: string;
  image: string;
  alt: string;
  eyebrow?: string;
  title?: string;
  ctaLabel?: string;
  ctaHref?: string;
  objectPosition?: string;
  isBannerGraphic?: boolean;
}

export interface DiscoverCard {
  title: string;
  href: string;
  image: string;
  alt: string;
}

export interface NewsItem {
  title: string;
  subtitle: string;
  href: string;
}

export interface BestPractice {
  number: number;
  title: string;
  inception: string;
  status: string;
  objectives: string[];
}
