import { useState } from 'react';
import {
  Bot,
  Brain,
  Briefcase,
  Building2,
  ChevronDown,
  ChevronRight,
  Cog,
  Cpu,
  Database,
  FlaskConical,
  Monitor,
  Users,
  Wrench,
  Zap,
} from 'lucide-react';
import {
  DEPARTMENTS_MEGA_MENU,
  MAIN_NAV_ITEMS,
  TOP_UTILITY_LINKS,
} from '@/homepage/homepageData';
import type { NavLinkItem } from '@/homepage/types';
import { cn } from '@/lib/utils';

interface MainNavbarProps {
  mobileMenuOpen: boolean;
  onCloseMobileMenu: () => void;
}

function DeptIcon({ name }: { name?: string }) {
  const cls = 'h-4 w-4 shrink-0 text-[#555555]';
  switch (name) {
    case 'bot':
      return <Bot className={cls} />;
    case 'building':
      return <Building2 className={cls} />;
    case 'monitor':
      return <Monitor className={cls} />;
    case 'cpu':
    case 'chip':
      return <Cpu className={cls} />;
    case 'database':
      return <Database className={cls} />;
    case 'cog':
      return <Cog className={cls} />;
    case 'briefcase':
      return <Briefcase className={cls} />;
    case 'brain':
      return <Brain className={cls} />;
    case 'zap':
      return <Zap className={cls} />;
    case 'wrench':
      return <Wrench className={cls} />;
    case 'flask':
      return <FlaskConical className={cls} />;
    case 'users':
      return <Users className={cls} />;
    default:
      return null;
  }
}

export function MainNavbar({ mobileMenuOpen, onCloseMobileMenu }: MainNavbarProps) {
  const [activeDesktopMenu, setActiveDesktopMenu] = useState<string | null>(null);
  const [expandedMobileKey, setExpandedMobileKey] = useState<string | null>(null);

  const toggleMobileSection = (key: string) => {
    setExpandedMobileKey((prev) => (prev === key ? null : key));
  };

  return (
    <>
      {/* Sticky Coral-Red Desktop Navigation Bar */}
      <nav
        aria-label="Main navigation"
        className="sticky top-0 z-40 hidden w-full bg-[#dc4444] text-white shadow-sm lg:block"
        onMouseLeave={() => setActiveDesktopMenu(null)}
      >
        <div className="relative mx-auto flex max-w-[1380px] items-center justify-center px-4">
          <ul className="flex flex-wrap items-center justify-center gap-x-1 xl:gap-x-2">
            {MAIN_NAV_ITEMS.map((item) => {
              const isHome = item.label === 'HOME';
              const isDepartments = item.label === 'DEPARTMENTS';
              const hasDropdown = isDepartments || (item.children && item.children.length > 0);
              const isOpen = activeDesktopMenu === item.label;

              return (
                <li
                  key={item.label}
                  className={cn('relative', isDepartments && 'static')}
                  onMouseEnter={() => hasDropdown && setActiveDesktopMenu(item.label)}
                  onFocus={() => hasDropdown && setActiveDesktopMenu(item.label)}
                >
                  <a
                    href={item.href}
                    target={isHome ? undefined : '_blank'}
                    rel={isHome ? undefined : 'noopener noreferrer'}
                    className={cn(
                      'relative inline-flex items-center gap-1 px-2.5 py-3.5 text-[13px] font-semibold uppercase tracking-[0.02em] transition-colors xl:px-3',
                      isHome || isOpen ? 'text-[#111111]' : 'text-white hover:text-[#111111]',
                    )}
                    aria-haspopup={hasDropdown ? 'true' : undefined}
                    aria-expanded={hasDropdown ? isOpen : undefined}
                  >
                    <span>{item.label}</span>
                    <span
                      className={cn(
                        'absolute right-2 bottom-0 left-2 h-[3px] bg-black transition-opacity',
                        isHome || isOpen ? 'opacity-100' : 'opacity-0',
                      )}
                      aria-hidden="true"
                    />
                  </a>

                  {/* Standard dropdown submenu */}
                  {!isDepartments && item.children && isOpen && (
                    <ul className="absolute top-full left-0 z-50 min-w-[240px] border-t-2 border-black bg-[#f2f2f2] py-1.5 text-left text-[#192f59] shadow-xl">
                      {item.children.map((sub: NavLinkItem) => (
                        <li key={sub.label} className="group/sub relative">
                          <a
                            href={sub.href}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="flex items-center justify-between px-4 py-2 text-[13px] font-medium text-[#222222] transition-colors hover:bg-[#e5e5e5] hover:text-[#192f59]"
                          >
                            <span>{sub.label}</span>
                            {sub.children && sub.children.length > 0 && (
                              <ChevronRight className="h-3.5 w-3.5 text-slate-500" />
                            )}
                          </a>
                          {sub.children && sub.children.length > 0 && (
                            <ul className="absolute top-0 left-full hidden min-w-[210px] border-l border-slate-200 bg-[#f2f2f2] py-1.5 shadow-xl group-hover/sub:block">
                              {sub.children.map((nested) => (
                                <li key={nested.label}>
                                  <a
                                    href={nested.href}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="block px-4 py-2 text-[13px] text-[#222222] transition-colors hover:bg-[#e5e5e5] hover:text-[#192f59]"
                                  >
                                    {nested.label}
                                  </a>
                                </li>
                              ))}
                            </ul>
                          )}
                        </li>
                      ))}
                    </ul>
                  )}

                  {/* 3-Column Departments Mega Menu matching official AIEMS layout */}
                  {isDepartments && isOpen && (
                    <div className="absolute top-full right-0 left-0 z-50 border-t-2 border-black bg-[#f2f2f2] text-left shadow-2xl">
                      <div className="mx-auto grid max-w-[1380px] grid-cols-3 divide-x divide-slate-300/70 px-6 py-7">
                        {/* Column 1: Undergraduate */}
                        <div className="pr-8">
                          <h3 className="mb-4 text-[15px] font-semibold text-[#192f59]">
                            {DEPARTMENTS_MEGA_MENU.undergraduate.heading}
                          </h3>
                          <ul className="space-y-3">
                            {DEPARTMENTS_MEGA_MENU.undergraduate.items.map((dept) => (
                              <li key={dept.label}>
                                <a
                                  href={dept.href}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="flex items-start gap-2.5 text-[13px] text-[#444444] transition-colors hover:text-[#192f59]"
                                >
                                  <span className="mt-0.5">
                                    <DeptIcon name={dept.icon} />
                                  </span>
                                  <span>{dept.label}</span>
                                </a>
                              </li>
                            ))}
                          </ul>
                        </div>

                        {/* Column 2: Postgraduate, Polytechnic, Other */}
                        <div className="space-y-5 px-8">
                          <div>
                            <h3 className="mb-3 text-[15px] font-semibold text-[#192f59]">
                              {DEPARTMENTS_MEGA_MENU.postgraduate.heading}
                            </h3>
                            <ul className="space-y-2.5">
                              {DEPARTMENTS_MEGA_MENU.postgraduate.items.map((dept) => (
                                <li key={dept.label}>
                                  <a
                                    href={dept.href}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="flex items-start gap-2.5 text-[13px] text-[#444444] transition-colors hover:text-[#192f59]"
                                  >
                                    <span className="mt-0.5">
                                      <DeptIcon name={dept.icon} />
                                    </span>
                                    <span>{dept.label}</span>
                                  </a>
                                </li>
                              ))}
                            </ul>
                          </div>

                          <div>
                            <h4 className="mb-2.5 text-[14px] font-semibold text-[#192f59]">
                              {DEPARTMENTS_MEGA_MENU.polytechnic.heading}
                            </h4>
                            <ul className="space-y-2">
                              {DEPARTMENTS_MEGA_MENU.polytechnic.items.map((dept) => (
                                <li key={dept.label}>
                                  <a
                                    href={dept.href}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="flex items-start gap-2.5 text-[13px] text-[#444444] transition-colors hover:text-[#192f59]"
                                  >
                                    <span className="mt-0.5">
                                      <DeptIcon name={dept.icon} />
                                    </span>
                                    <span>{dept.label}</span>
                                  </a>
                                </li>
                              ))}
                            </ul>
                          </div>

                          <div>
                            <h4 className="mb-2.5 text-[14px] font-semibold text-[#192f59]">
                              {DEPARTMENTS_MEGA_MENU.other.heading}
                            </h4>
                            <ul className="space-y-2">
                              {DEPARTMENTS_MEGA_MENU.other.items.map((dept) => (
                                <li key={dept.label}>
                                  <a
                                    href={dept.href}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="flex items-start gap-2.5 text-[13px] text-[#444444] transition-colors hover:text-[#192f59]"
                                  >
                                    <span className="mt-0.5">
                                      <DeptIcon name={dept.icon} />
                                    </span>
                                    <span>{dept.label}</span>
                                  </a>
                                </li>
                              ))}
                            </ul>
                          </div>
                        </div>

                        {/* Column 3: Institutional logo + overview blurb */}
                        <div className="pl-8">
                          <img
                            src="/assets/aiems-header-logo.png"
                            alt="AIEMS Bengaluru logo"
                            className="mb-5 h-14 w-auto object-contain"
                          />
                          <p className="text-[13.5px] leading-relaxed text-[#444444]">
                            {DEPARTMENTS_MEGA_MENU.blurb}
                          </p>
                        </div>
                      </div>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      </nav>

      {/* Mobile Slide-Down Drawer Navigation */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-x-0 top-0 z-50 max-h-screen overflow-y-auto bg-[#181818] text-white shadow-2xl lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Mobile navigation menu"
        >
          <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
            <span className="text-sm font-semibold tracking-wide text-[#f36b3b]">
              AIEMS Navigation
            </span>
            <button
              type="button"
              onClick={onCloseMobileMenu}
              className="rounded px-2.5 py-1 text-xs font-medium text-white/90 hover:bg-white/10"
            >
              Close ✕
            </button>
          </div>
          <ul className="divide-y divide-white/10 px-5 py-2">
            {MAIN_NAV_ITEMS.map((item) => {
              const isDepartments = item.label === 'DEPARTMENTS';
              const subItems = isDepartments
                ? [
                    ...DEPARTMENTS_MEGA_MENU.undergraduate.items,
                    ...DEPARTMENTS_MEGA_MENU.postgraduate.items,
                    ...DEPARTMENTS_MEGA_MENU.polytechnic.items,
                    ...DEPARTMENTS_MEGA_MENU.other.items,
                  ]
                : item.children;
              const isExpanded = expandedMobileKey === item.label;

              return (
                <li key={item.label} className="py-1">
                  {subItems && subItems.length > 0 ? (
                    <>
                      <button
                        type="button"
                        onClick={() => toggleMobileSection(item.label)}
                        className="flex w-full items-center justify-between py-2.5 text-left text-sm font-semibold uppercase tracking-wide text-white"
                      >
                        <span>{item.label}</span>
                        <ChevronDown
                          className={cn(
                            'h-4 w-4 text-white/70 transition-transform',
                            isExpanded && 'rotate-180',
                          )}
                        />
                      </button>
                      {isExpanded && (
                        <ul className="space-y-1.5 pb-3 pl-4">
                          {subItems.map((sub) => (
                            <li key={sub.label}>
                              <a
                                href={sub.href}
                                target="_blank"
                                rel="noopener noreferrer"
                                onClick={onCloseMobileMenu}
                                className="block py-1 text-[13px] text-white/80 hover:text-[#51be78]"
                              >
                                {sub.label}
                              </a>
                            </li>
                          ))}
                        </ul>
                      )}
                    </>
                  ) : (
                    <a
                      href={item.href}
                      target={item.label === 'HOME' ? undefined : '_blank'}
                      rel={item.label === 'HOME' ? undefined : 'noopener noreferrer'}
                      onClick={onCloseMobileMenu}
                      className="block py-2.5 text-sm font-semibold uppercase tracking-wide text-white hover:text-[#f36b3b]"
                    >
                      {item.label}
                    </a>
                  )}
                </li>
              );
            })}
          </ul>
          <div className="border-t border-white/10 bg-[#192f59] px-5 py-4">
            <div className="flex flex-wrap gap-3 text-xs text-white/85">
              {TOP_UTILITY_LINKS.map((link) => (
                <a
                  key={link.label}
                  href={link.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="hover:text-[#f36b3b]"
                >
                  {link.label}
                </a>
              ))}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
