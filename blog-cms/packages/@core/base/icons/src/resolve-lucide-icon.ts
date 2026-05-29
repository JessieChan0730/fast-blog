import type { Component } from 'vue';

import {
  BarChart3,
  Bell,
  ChartArea,
  Cog,
  Eye,
  FileText,
  FolderTree,
  IdCard,
  Images,
  KeyRound,
  LayoutDashboard,
  Link2,
  MessageSquare,
  Route,
  Settings,
  ShieldCheck,
  Tags,
  User,
  UserCog,
  Users,
} from 'lucide-vue-next';

const LUCIDE_PREFIX = 'lucide:';

const lucideIconMap: Record<string, Component> = {
  'area-chart': ChartArea,
  'bar-chart-3': BarChart3,
  bell: Bell,
  'chart-area': ChartArea,
  cog: Cog,
  eye: Eye,
  'file-text': FileText,
  'folder-tree': FolderTree,
  'id-card': IdCard,
  images: Images,
  'key-round': KeyRound,
  'layout-dashboard': LayoutDashboard,
  'link-2': Link2,
  'message-square': MessageSquare,
  route: Route,
  settings: Settings,
  'shield-check': ShieldCheck,
  tags: Tags,
  user: User,
  'user-cog': UserCog,
  users: Users,
};

function resolveLucideIcon(icon?: unknown): Component | undefined {
  if (typeof icon !== 'string' || !icon.startsWith(LUCIDE_PREFIX)) {
    return undefined;
  }

  return lucideIconMap[icon.slice(LUCIDE_PREFIX.length)];
}

export { resolveLucideIcon };
