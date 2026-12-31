/* ==========================================================================
   YUJ STUDIO — MARKETING INTELLIGENCE OS / 01
   Unified Frontend Architecture, Offline Demo Adapter & Live Gateway Client
   ========================================================================== */
'use strict';

// --------------------------------------------------------------------------
// 1. DOM SELECTOR & ICON REGISTRY
// --------------------------------------------------------------------------
const $ = id => document.getElementById(id);

const icons = {
  overview: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>',
  grid: '<rect x="3" y="3" width="18" height="18" rx="2.5"/><path d="M3 9h18M9 9v12M15 9v12"/>',
  sparkles: '<path d="m12 3 1.8 6.2L20 11l-6.2 1.8L12 19l-1.8-6.2L4 11l6.2-1.8L12 3Z"/><path d="m19 18 .8 1.2L21 20l-1.2.8L19 22l-.8-1.2L17 20l1.2-.8L19 18ZM4 2l.7 1.3L6 4l-1.3.7L4 6l-.7-1.3L2 4l1.3-.7L4 2Z"/>',
  check: '<path d="m5 12 4 4L19 6"/><rect x="2.5" y="2.5" width="19" height="19" rx="5"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2.5"/><path d="M7 3v4m10-4v4M3 10h18"/>',
  chart: '<path d="M4 19V9m5 10V5m5 14v-7m5 7V3"/><path d="M2 21h20"/>',
  activity: '<path d="M2 12h4l3-7 5 14 3-7h5"/>',
  sliders: '<path d="M4 7h16M4 17h16M9 3v8m6 2v8"/><circle cx="9" cy="7" r="2" fill="none"/><circle cx="15" cy="17" r="2" fill="none"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/>',
  bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9Z"/><path d="M10 21h4"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
  menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
  close: '<path d="M5 5 19 19M19 5 5 19"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  arrow: '<path d="M4 12h16M14 6l6 6-6 6"/>',
  arrowUp: '<path d="M5 19 19 5M8 5h11v11"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7h.01"/>',
  image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 16-5-5L5 21"/>',
  video: '<rect x="2.5" y="5" width="14" height="14" rx="2"/><path d="m17 10 5-3v10l-5-3"/>',
  pause: '<path d="M8 4v16M16 4v16"/>',
  play: '<path d="m7 4 13 8L7 20V4Z"/>',
  shield: '<path d="m12 2 8 4v6c0 5-3 8-8 10-5-2-8-5-8-10V6l8-4Z"/><path d="m9 12 2 2 4-4"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
  send: '<path d="m22 2-8 20-4-8-8-4 20-8Z"/><path d="M22 2 10 14"/>',
  network: '<rect x="9" y="2" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="16" y="16" width="6" height="6" rx="1"/><path d="M12 8v4M5 16v-4h14v4"/>',
  alert: '<path d="M12 3 2 21h20L12 3Z"/><path d="M12 9v5M12 17h.01"/>',
  refresh: '<path d="M21 12a9 9 0 1 1-3-7M21 3v6h-6"/>',
  filter: '<path d="M3 5h18l-7 8v5l-4 2v-7L3 5Z"/>',
  users: '<circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0 1 12 0v2H3ZM17 11a3 3 0 0 0 0-6M17 14a5 5 0 0 1 4 5v1"/>',
  lock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V6a4 4 0 0 1 8 0v4"/>',
  link: '<path d="M10 13a5 5 0 0 0 7 .2l2-2a5 5 0 0 0-7-7l-1 1M14 11a5 5 0 0 0-7-.2l-2 2a5 5 0 0 0 7 7l1-1"/>',
  upload: '<path d="M12 16V3m-5 5 5-5 5 5"/><path d="M4 16v4h16v-4"/>',
  eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
  edit: '<path d="m16 4 4 4-11 11-5 1 1-5L16 4Z"/><path d="M14 6l4 4"/>',
  circleCheck: '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
  trend: '<path d="M3 17 9 11l4 4 8-9"/><path d="M15 6h6v6"/>',
  back: '<path d="m14 5-7 7 7 7M7 12h14"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
  moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  chevronLeft: '<path d="m15 18-6-6 6-6"/>',
  zap: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
  heart: '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
  message: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  bookmark: '<path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/>',
  share: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/>',
  instagram: '<rect x="2" y="2" width="20" height="20" rx="5" ry="5"/><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"/><line x1="17.5" y1="6.5" x2="17.51" y2="6.5"/>',
  facebook: '<path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/>',
  linkedin: '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z"/><rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/>',
  calendarView: '<rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="3" y1="15" x2="21" y2="15"/><line x1="9" y1="3" x2="9" y2="21"/><line x1="15" y1="3" x2="15" y2="21"/>',
  listView: '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/>',
  external: '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>',
  tiktok: '<path d="M9 12a4 4 0 1 0 4 4V4a5 5 0 0 0 5 5"/>',
  youtube: '<path d="M2.5 17a24.12 24.12 0 0 1 0-10 2 2 0 0 1 1.4-1.4 49.56 49.56 0 0 1 16.2 0A2 2 0 0 1 21.5 7a24.12 24.12 0 0 1 0 10 2 2 0 0 1-1.4 1.4 49.55 49.55 0 0 1-16.2 0A2 2 0 0 1 2.5 17"/><polygon points="10 15 15 12 10 9 10 15"/>',
  twitter: '<path d="M4 4l11.733 16h4.267l-11.733-16zM4 20l6.768-6.768M20 4l-6.768 6.768"/>',
  dollar: '<line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>',
  gavel: '<path d="m14 13-7.5 7.5a2.12 2.12 0 1 1-3-3L11 10"/><path d="m16 16 6-6"/><path d="m8 8 6-6"/><path d="m9 7 8 8"/><path d="m21 11-8-8"/>',
  briefcase: '<rect x="2" y="7" width="20" height="14" rx="2" ry="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
  megaphone: '<path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/>',
  layers: '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
  trendingUp: '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>'
};

function icon(name) {
  return `<i data-icon="${name}" aria-hidden="true"><svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">${icons[name] || icons.info}</svg></i>`;
}

function hydrateIcons(root = document) {
  root.querySelectorAll('i[data-icon]').forEach(el => {
    if (!el.querySelector('svg')) {
      el.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">${icons[el.dataset.icon] || icons.info}</svg>`;
    }
  });
}

// --------------------------------------------------------------------------
// 2. HELPER UTILITIES & FORMATTERS
// --------------------------------------------------------------------------
const e = v => String(v ?? '').replace(/[&<>"']/g, s => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[s]));

const trunc = (v, n = 76) => {
  const str = String(v || '');
  return str.length > n ? str.slice(0, n - 1) + '…' : str;
};

const formatNumber = n => (typeof n === 'number' && Number.isFinite(n)) ? Intl.NumberFormat('en-IN').format(n) : '—';

const getUserTimezone = () => (
  state?.userTimezone ||
  (typeof Intl !== 'undefined' && Intl.DateTimeFormat().resolvedOptions().timeZone) ||
  'Asia/Kolkata'
);

const parseApiDate = v => {
  if (!v) return null;
  if (v instanceof Date) return v;
  const s = String(v).trim();
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/.test(s)) {
    return new Date(s + 'Z');
  }
  return new Date(s);
};

const dateLabel = (v, opts) => v ? parseApiDate(v).toLocaleDateString('en-IN', opts || { day: 'numeric', month: 'short', year: 'numeric', timeZone: getUserTimezone() }) : 'Not set';

const timeLabel = v => v ? parseApiDate(v).toLocaleString('en-IN', {
  day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', hour12: true, timeZone: getUserTimezone()
}) : 'Unscheduled';

const timeAgo = (v) => {
  if (!v) return 'Recent';
  const diff = Math.max(0, Date.now() - parseApiDate(v).getTime());
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'Just now';
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
};

const localISO = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

const startWeek = d => {
  const x = new Date(d);
  x.setHours(0, 0, 0, 0);
  x.setDate(x.getDate() - ((x.getDay() + 6) % 7));
  return x;
};

const addDays = (d, n) => {
  const x = new Date(d);
  x.setDate(x.getDate() + n);
  return x;
};

const dt = (days, hour = 11) => {
  const d = addDays(new Date(), days);
  d.setHours(hour, 0, 0, 0);
  return d.toISOString();
};

const rid = prefix => `${prefix}-${crypto.randomUUID().slice(0, 12)}`;

// --------------------------------------------------------------------------
// 3. APPLICATION STATE & ENVIRONMENT
// --------------------------------------------------------------------------
const env = {
  mode: 'demo',
  socialConfigured: false,
  rendererConfigured: false,
  platformCapabilities: {}
};

const state = {
  page: 'overview',
  pulsePeriod: '30', // '7' | '30' | '90'
  pulseHoverIndex: null,
  pulseLoading: false,
  pulseError: null,
  perfPeriod: '30', // '7' | '30' | '90'
  perfPlatform: 'all', // 'all' | 'instagram' | 'facebook' | 'linkedin' | 'youtube'
  perfBrand: 'all',
  perfCampaign: '', // campaign id or '' for all
  perfLoading: false,
  perfError: null,
  perfHoverIndex: null,
  theme: 'dark',
  sidebarCollapsed: false,
  busy: false,
  loading: false,
  data: null,
  accounts: [],
  brands: [],
  campaigns: [],
  plans: [],
  content: [],
  jobs: [],
  production: [],
  ops: {},
  insights: {},
  renderer: {},
  strategies: [],
  activeStrategy: null,
  activeBrief: null,
  activeCaptions: null,
  selectedCaptionStyle: 'educational',
  contentScores: {},
  contentVersions: {},
  learning: null,
  learningBrand: 'all',
  intelBrand: '',
  media: new Map(),
  selectedCampaign: '',
  campaignsViewMode: 'grid', // 'grid' | 'list'
  brandFilter: 'all',
  campaignStatusFilter: 'all',
  reviewTab: 'draft',
  calendarStart: startWeek(new Date()),
  calendarViewMode: 'month', // 'month' | 'week'
  calendarMonth: new Date(new Date().getFullYear(), new Date().getMonth(), 1),
  calendarSelectedDate: new Date(),
  calendarPlatformFilter: 'all', // 'all' | 'instagram' | 'facebook' | 'linkedin'
  calendarStatusFilter: 'all', // 'all' | 'scheduled' | 'published' | 'held' | 'failed'
  analyticsMetricTab: 'reach', // 'reach' | 'views' | 'engagement' | 'saves_shares'
  analyticsPlatformFilter: 'all', // 'all' | 'instagram' | 'facebook' | 'linkedin'
  analyticsPeriodDays: 30, // 7 | 14 | 30 | 90
  analyticsSearchQuery: '',
  analyticsSortCol: 'reach', // 'reach' | 'views' | 'likes' | 'comments' | 'saved' | 'shares'
  analyticsSortDir: 'desc',
  search: '',
  user: 'Workspace Admin',
  csrf: '',
  workspaceId: '',
  role: 'OWNER',
  brandAccessMode: 'all',
  workspaces: [],
  saasTab: 'workspaces',
  membersData: { members: [], invitations: [] },
  plansData: { plans: [], stripe_configured: false },
  entitlements: null,
  reviewLinks: [],
  agencyReport: null,
  sharedCalendar: [],
  notifications: [],
  notificationUnreadCount: 0,
  notificationPrefs: null,
  auditData: null,
  privacySettings: null,
  ecosystemOffers: [],
  ecosystemPersonas: [],
  ecosystemEvents: [],
  ecosystemFieldLeads: [],
  ecosystemCampaignAttr: null,
  phase2Crm: [],
  phase2Tasks: [],
  phase2Handoffs: [],
  phase2Lifecycle: [],
  phase3Chats: [],
  phase3Budget: null,
  phase3Dashboard: null,
  phase3RoleView: 'marketing',
  phase3AbResult: null,
  ecosystemDlq: [],
  ecosystemCircuits: [],
  ytOutliersResult: null,
  ecoLifecycleTab: 'startup_venture',
  lastCreatedInvite: null,
  lastCreatedReviewLink: null,
  alertCount: 0,
  plannerBrand: '',
  plannerPlatform: 'instagram',
  plannerTopics: '',
  plannerWeek: '',
  creativeZoom: 100,
  creativeActiveSlot: null,
  analyticsMetricFilter: 'all', // 'all' | 'reach' | 'views'
  analyticsPeriod: '30', // '30' | '60' | '90'
  creativeFacts: [
    'Saturday life-education sessions are open to all community children.',
    'Focus on critical inquiry, collaborative problem solving, and confidence building.'
  ]
};

let popupReturnFocus = null;

// --------------------------------------------------------------------------
// 4. OFFLINE DEMO REPOSITORY (ILLUSTRATIVE SEEDED DATA)
// --------------------------------------------------------------------------
const DEMO_KEY = 'yuj.marketing.frontend.demo.v2';

function freshDemo() {
  const foundation = 'yuj-foundation', crack = 'yuj-greenbuild', world = 'yuj-world';
  
  const campaign1 = {
    id: 'life-education-oct',
    name: 'Life Education · Everyday Growth',
    objective: 'awareness',
    status: 'active',
    brands: [foundation],
    created_by: 'YUJ Team',
    version: 1,
    created_at: dt(-15)
  };
  
  const campaign2 = {
    id: 'crack-filler-launch',
    name: 'YUJ Crack Filler · Product Stories',
    objective: 'sales',
    status: 'active',
    brands: [crack, world],
    created_by: 'YUJ Team',
    version: 1,
    created_at: dt(-8)
  };
  
  const campaign3 = {
    id: 'community-commerce',
    name: 'Community Commerce · Retail Connect',
    objective: 'trust',
    status: 'draft',
    brands: [world],
    created_by: 'YUJ Team',
    version: 1,
    created_at: dt(-2)
  };

  const accountList = [
    { id: 'ig-foundation-demo', brand: foundation, platform: 'instagram', label: 'YUJ Foundation · Instagram', ready: true },
    { id: 'fb-foundation-demo', brand: foundation, platform: 'facebook', label: 'YUJ Foundation · Facebook', ready: true },
    { id: 'li-foundation-demo', brand: foundation, platform: 'linkedin', label: 'YUJ Foundation · LinkedIn', ready: true },
    { id: 'fb-greenbuild-demo', brand: crack, platform: 'facebook', label: 'YUJ GreenBuild · Facebook', ready: true },
    { id: 'ig-greenbuild-demo', brand: crack, platform: 'instagram', label: 'YUJ GreenBuild · Instagram', ready: true },
    { id: 'li-world-demo', brand: world, platform: 'linkedin', label: 'YUJ World · LinkedIn', ready: true },
    { id: 'ig-world-demo', brand: world, platform: 'instagram', label: 'YUJ World · Instagram', ready: true }
  ];

  const content = [
    {
      id: 'draft-education',
      brand: foundation,
      campaign_id: campaign1.id,
      caption: 'How our Saturday Programme works — learn together, ask questions and explore life education with real practical guidance.',
      media_id: 'sample',
      status: 'draft',
      content_type: 'image',
      created_at: dt(-1),
      language: 'en',
      alt_text: 'Illustrated YUJ Foundation learning programme poster showcasing children in active dialogue.',
      preview_url: 'assets/engine15-sample.png'
    },
    {
      id: 'draft-product',
      brand: crack,
      campaign_id: campaign2.id,
      caption: 'When a wall crack needs attention, start by understanding the right repair process before choosing your materials.',
      media_id: 'mock-2',
      status: 'draft',
      content_type: 'image',
      created_at: dt(-2),
      language: 'en'
    },
    {
      id: 'approved-product',
      brand: crack,
      campaign_id: campaign2.id,
      caption: 'YUJ Crack Filler — 3 critical questions every homeowner should ask before beginning exterior wall repairs.',
      media_id: 'mock-3',
      status: 'approved',
      content_type: 'image',
      created_at: dt(-4),
      language: 'en',
      approved_at: dt(-3),
      approved_by: 'YUJ Team'
    },
    {
      id: 'approved-education',
      brand: foundation,
      campaign_id: campaign1.id,
      caption: 'Education is not limited to classrooms. Every everyday interaction is a chance to cultivate curiosity.',
      media_id: 'mock-1',
      status: 'approved',
      content_type: 'image',
      created_at: dt(-6),
      language: 'en',
      approved_at: dt(-5),
      approved_by: 'YUJ Team'
    },
    {
      id: 'content-li-impact',
      brand: world,
      campaign_id: campaign3.id,
      caption: 'Building resilient infrastructure requires verifiable craftsmanship and community accountability.',
      media_id: 'mock-4',
      status: 'approved',
      content_type: 'image',
      created_at: dt(-9),
      language: 'en',
      approved_at: dt(-8),
      approved_by: 'YUJ Team'
    },
    {
      id: 'content-curiosity',
      brand: foundation,
      campaign_id: campaign1.id,
      caption: 'Why everyday curiosity shapes children’s problem solving more than rote memorization.',
      media_id: 'mock-1',
      status: 'approved',
      content_type: 'image',
      created_at: dt(-5),
      language: 'en',
      approved_at: dt(-4),
      approved_by: 'YUJ Team'
    },
    {
      id: 'content-parent-workshop',
      brand: foundation,
      campaign_id: campaign1.id,
      caption: 'Parent workshop recap: 5 conversations to have with your middle schooler this week.',
      media_id: 'mock-1',
      status: 'approved',
      content_type: 'image',
      created_at: dt(-3),
      language: 'en',
      approved_at: dt(-2),
      approved_by: 'YUJ Team'
    }
  ];

  const jobs = [
    {
      id: 'post-1',
      content_id: 'approved-education',
      campaign_id: campaign1.id,
      account_id: 'ig-foundation-demo',
      platform: 'instagram',
      snapshot_type: 'image',
      status: 'published',
      run_at: dt(-14, 10),
      created_at: dt(-16),
      published_at: dt(-14, 10),
      remote_post_id: 'META-IG-20261017-01'
    },
    {
      id: 'post-2',
      content_id: 'approved-product',
      campaign_id: campaign2.id,
      account_id: 'fb-greenbuild-demo',
      platform: 'facebook',
      snapshot_type: 'image',
      status: 'published',
      run_at: dt(-10, 15),
      created_at: dt(-12),
      published_at: dt(-10, 15),
      remote_post_id: 'META-FB-20261021-02'
    },
    {
      id: 'post-3',
      content_id: 'content-li-impact',
      campaign_id: campaign3.id,
      account_id: 'li-world-demo',
      platform: 'linkedin',
      snapshot_type: 'image',
      status: 'published',
      run_at: dt(-7, 11),
      created_at: dt(-9),
      published_at: dt(-7, 11),
      remote_post_id: 'LI-POST-20261024-03'
    },
    {
      id: 'post-4',
      content_id: 'content-curiosity',
      campaign_id: campaign1.id,
      account_id: 'ig-foundation-demo',
      platform: 'instagram',
      snapshot_type: 'image',
      status: 'published',
      run_at: dt(-4, 11),
      created_at: dt(-6),
      published_at: dt(-4, 11),
      remote_post_id: 'META-IG-20261027-04'
    },
    {
      id: 'post-5',
      content_id: 'content-parent-workshop',
      campaign_id: campaign1.id,
      account_id: 'fb-foundation-demo',
      platform: 'facebook',
      snapshot_type: 'image',
      status: 'published',
      run_at: dt(-2, 14),
      created_at: dt(-4),
      published_at: dt(-2, 14),
      remote_post_id: 'META-FB-20261029-05'
    },
    {
      id: 'post-6',
      content_id: 'approved-education',
      campaign_id: campaign1.id,
      account_id: 'ig-foundation-demo',
      platform: 'instagram',
      snapshot_type: 'image',
      status: 'scheduled',
      run_at: dt(0, 11),
      created_at: dt(-1)
    },
    {
      id: 'post-7',
      content_id: 'approved-product',
      campaign_id: campaign2.id,
      account_id: 'fb-greenbuild-demo',
      platform: 'facebook',
      snapshot_type: 'image',
      status: 'scheduled',
      run_at: dt(1, 18),
      created_at: dt(-1)
    },
    {
      id: 'post-8',
      content_id: 'content-li-impact',
      campaign_id: campaign3.id,
      account_id: 'li-world-demo',
      platform: 'linkedin',
      snapshot_type: 'image',
      status: 'scheduled',
      run_at: dt(2, 11),
      created_at: dt(-2)
    },
    {
      id: 'post-9',
      content_id: 'approved-product',
      campaign_id: campaign2.id,
      account_id: 'ig-greenbuild-demo',
      platform: 'instagram',
      snapshot_type: 'image',
      status: 'scheduled',
      run_at: dt(4, 16),
      created_at: dt(-1)
    },
    {
      id: 'post-10',
      content_id: 'approved-product',
      campaign_id: campaign2.id,
      account_id: 'fb-greenbuild-demo',
      platform: 'facebook',
      snapshot_type: 'image',
      status: 'held',
      run_at: dt(6, 12),
      created_at: dt(-2)
    },
    {
      id: 'post-11',
      content_id: 'approved-education',
      campaign_id: campaign1.id,
      account_id: 'ig-foundation-demo',
      platform: 'instagram',
      snapshot_type: 'image',
      status: 'scheduled',
      run_at: dt(8, 10),
      created_at: dt(-1)
    },
    {
      id: 'post-12',
      content_id: 'content-li-impact',
      campaign_id: campaign3.id,
      account_id: 'li-world-demo',
      platform: 'linkedin',
      snapshot_type: 'image',
      status: 'failed',
      run_at: dt(11, 17),
      created_at: dt(-2)
    }
  ];

  const base = startWeek(new Date());
  const slots = [
    'Why attention matters in daily learning',
    'How practical education builds confidence',
    'Questions families can ask about life skills'
  ].map((topic, i) => ({
    id: 'slot-education-' + i,
    campaign_id: campaign1.id,
    brand: foundation,
    platform: 'instagram',
    topic,
    scheduled_at: dt(i + 1, 11),
    state: 'proposed',
    evidence: 'verified_curriculum_guide',
    position: i
  }));

  return {
    brands: [
      {
        id: foundation,
        slug: foundation,
        name: 'YUJ Foundation',
        description: 'Community-led holistic life education and inquiry-based weekend learning workshops.',
        approval_required: true,
        timezone: 'Asia/Kolkata',
        profile: {
          configured: true,
          identity_summary: 'YUJ Foundation partners with parents and educators to nurture practical critical thinking in children.',
          target_audience: 'Parents of school-age children (ages 7–15) and community educators in urban & semi-urban India',
          industry: 'Life Education & Non-Profit Learning',
          brand_voice: 'Warm, reflective, grounded, practical',
          tone_guidelines: 'Ask thoughtful questions, cite real classroom exercises, never lecture or hype.',
          content_pillars: ['Life Education Dialogues', 'Weekend Inquiry Labs', 'Parent-Child Reflection'],
          products_services: ['Saturday Community Sessions', 'Family Reflection Guides'],
          competitors: ['Conventional Coaching Chains'],
          visual_identity: 'Warm forest-green backgrounds, hand-drawn framing lines, authentic candid workshop photos',
          brand_colors: ['#1F5E4B', '#E68A3E', '#F7F3EA'],
          logo_url: 'assets/engine15-sample.png',
          content_restrictions: 'guaranteed grades, exam topper, 100% pass, miracle intelligence',
          preferred_language: 'en'
        }
      },
      {
        id: crack,
        slug: crack,
        name: 'YUJ GreenBuild',
        description: 'Weather-resistant crack-filler compounds and practical masonry repair guidance.',
        approval_required: true,
        timezone: 'Asia/Kolkata',
        profile: {
          configured: true,
          identity_summary: 'YUJ GreenBuild builds durable structural crack fillers engineered for monsoon-exposed walls.',
          target_audience: 'Homeowners, civil contractors, and facility engineers troubleshooting dampness and plaster cracks',
          industry: 'Building Materials & Civil Repair',
          brand_voice: 'Technical, clear, straightforward, field-tested',
          tone_guidelines: 'Lead with repair diagnostics and surface preparation before mentioning SKUs.',
          content_pillars: ['Wall Diagnostics 101', 'Monsoon Waterproofing Prep', 'Contractor Field Checks'],
          products_services: ['YUJ Flexible Crack Filler', 'Exterior Damp-Shield Primer'],
          competitors: ['Legacy Acrylic Putty Brands'],
          visual_identity: 'High-contrast site photography, structural diagram overlays, clean safety amber accents',
          brand_colors: ['#1C3D5A', '#D97706', '#F8FAFC'],
          logo_url: '',
          content_restrictions: 'permanent zero maintenance, unbreakable forever, chemical-free miracle',
          preferred_language: 'hinglish'
        }
      },
      {
        id: world,
        slug: world,
        name: 'YUJ World',
        description: 'Community-first retail partner network connecting ethical makers and neighborhood shops.',
        approval_required: true,
        timezone: 'Asia/Kolkata',
        profile: {
          configured: true,
          identity_summary: 'YUJ World connects local retailers with curated sustainable household essentials.',
          target_audience: 'Independent neighborhood store owners and ethical product entrepreneurs',
          industry: 'Community Commerce & Retail Network',
          brand_voice: 'Collaborative, practical, entrepreneurial, trustworthy',
          tone_guidelines: 'Highlight real store owners, transparent margins, and community resilience.',
          content_pillars: ['Neighborhood Retailer Spotlights', 'Sustainable Supply Transparency', 'Shelf Storytelling'],
          products_services: ['YUJ Partner Retail Onboarding', 'Curated Eco-Pack Distribution'],
          competitors: ['Dark-Store Quick-Commerce Giants'],
          visual_identity: 'Clean storefront portraiture with deep indigo framing and teal data highlights',
          brand_colors: ['#4A3478', '#18C99A', '#111827'],
          logo_url: '',
          content_restrictions: 'get rich quick, passive income guaranteed',
          preferred_language: 'en'
        }
      }
    ],
    accounts: accountList,
    campaigns: [campaign1, campaign2, campaign3],
    plans: [{
      id: 'plan-education-demo',
      campaign_id: campaign1.id,
      start_date: localISO(base),
      timezone: 'Asia/Kolkata',
      created_at: dt(-1),
      slots
    }],
    content,
    jobs,
    production: [{
      id: 'prod-demo-1',
      slot_id: 'slot-education-0',
      campaign_id: campaign1.id,
      brand: foundation,
      platform: 'instagram',
      engine: 'yuj-design',
      status: 'imported',
      content_id: 'draft-education',
      generation_id: 'gen-engine15-001',
      variant_id: 'default',
      created_at: dt(-1)
    }],
    strategies: [],
    briefs: [],
    workspaces: [
      {
        id: 'wks-demo-agency',
        name: 'YUJ Ecosystem Agency',
        slug: 'yuj-ecosystem-agency',
        kind: 'agency',
        client_name: null,
        plan_tier: 'AGENCY',
        subscription_status: 'active',
        your_role: 'OWNER',
        brand_access_mode: 'all',
        privacy_settings: { export_redact_secrets: true, audit_retention_days: 90, pii_masking: false }
      },
      {
        id: 'wks-demo-client-1',
        name: 'Ahaar Organics · Client Portal',
        slug: 'ahaar-organics-client',
        kind: 'client',
        client_name: 'Ahaar Organics',
        plan_tier: 'PRO',
        subscription_status: 'active',
        your_role: 'OWNER',
        brand_access_mode: 'all',
        privacy_settings: { export_redact_secrets: true, audit_retention_days: 90, pii_masking: true }
      }
    ],
    membersData: {
      members: [
        { user_id: 'usr-owner-1', email: 'owner@yuj.studio', full_name: 'Aarav Lead', role: 'OWNER', brand_access_mode: 'all', brand_permissions: [] },
        { user_id: 'usr-editor-1', email: 'maya.editor@yuj.studio', full_name: 'Maya Strategist', role: 'EDITOR', brand_access_mode: 'restricted', brand_permissions: [{ brand_id: foundation, can_view: true, can_edit: true, can_approve: false, can_publish: true }] },
        { user_id: 'usr-approver-1', email: 'client.reviewer@ahaar.in', full_name: 'Rohan Approver', role: 'APPROVER', brand_access_mode: 'restricted', brand_permissions: [{ brand_id: foundation, can_view: true, can_edit: false, can_approve: true, can_publish: false }] },
        { user_id: 'usr-viewer-1', email: 'analyst@yuj.studio', full_name: 'Neha Analyst', role: 'VIEWER', brand_access_mode: 'all', brand_permissions: [] }
      ],
      invitations: [
        { id: 'inv-demo-1', email: 'partner@yuj.studio', role: 'ADMIN', status: 'pending', expires_at: dt(5), created_at: dt(-1) }
      ]
    },
    notifications: [
      { id: 'ntf-1', event_type: 'content_awaiting_approval', severity: 'info', title: 'Draft awaiting approval', message: 'Saturday Programme draft is waiting in the Review Queue.', read: false, email_status: 'unconfigured', created_at: dt(-1) },
      { id: 'ntf-2', event_type: 'post_published', severity: 'success', title: 'Post published to Instagram', message: 'Education post published cleanly (META-IG-20261027-04).', read: true, email_status: 'unconfigured', created_at: dt(-2) }
    ],
    notificationPrefs: {
      in_app_enabled: true,
      email_enabled: false,
      email_address: 'owner@yuj.studio',
      email_provider_configured: false,
      events: {
        content_awaiting_approval: true,
        content_approved: true,
        content_rejected: true,
        post_published: true,
        publishing_failed: true,
        instagram_token_expiring: true,
        account_disconnected: true,
        scheduled_job_failed: true
      }
    },
    reviewLinks: [
      { id: 'rev-demo-1', title: 'October Foundation Batch Review', brand_id: foundation, content_ids: ['draft-education'], allow_decision: true, expires_at: dt(7), revoked: false, created_at: dt(-1) }
    ],
    auditData: {
      monitoring: { accounts_total: 7, accounts_needing_reauth: 0, failed_or_uncertain_jobs: 1 },
      audit_logs: [
        { id: 'aud-1', user_email: 'owner@yuj.studio', action: 'workspace_created', resource_type: 'workspace', resource_id: 'wks-demo-agency', created_at: dt(-5) },
        { id: 'aud-2', user_email: 'maya.editor@yuj.studio', action: 'content_created', resource_type: 'content', resource_id: 'draft-education', created_at: dt(-1) }
      ],
      account_history: [
        { id: 'aud-ig-1', action: 'instagram_oauth_connected', resource_id: 'ig-foundation-demo', actor: 'owner@yuj.studio', created_at: dt(-10) }
      ],
      publishing_history: jobs.slice(0, 6).map(j => ({
        job_id: j.id,
        status: String(j.status || 'scheduled').toUpperCase(),
        remote_media_id: j.remote_post_id || null,
        retry_count: 0,
        scheduled_at: j.run_at,
        published_at: j.published_at || null
      }))
    }
  };
}

function loadDemo() {
  try {
    const data = localStorage.getItem(DEMO_KEY);
    const parsed = data ? JSON.parse(data) : null;
    if (parsed?.accounts && parsed?.campaigns && parsed.campaigns.length >= 3) {
      const seed = freshDemo();
      if (!Array.isArray(parsed.brands) || !parsed.brands.length) parsed.brands = seed.brands;
      if (!Array.isArray(parsed.workspaces)) parsed.workspaces = seed.workspaces;
      if (!parsed.membersData) parsed.membersData = seed.membersData;
      if (!Array.isArray(parsed.notifications)) parsed.notifications = seed.notifications;
      if (!parsed.notificationPrefs) parsed.notificationPrefs = seed.notificationPrefs;
      if (!Array.isArray(parsed.reviewLinks)) parsed.reviewLinks = seed.reviewLinks;
      if (!parsed.auditData) parsed.auditData = seed.auditData;
      return parsed;
    }
  } catch {}
  return freshDemo();
}

function saveDemo() {
  if (env.mode === 'demo') {
    try {
      localStorage.setItem(DEMO_KEY, JSON.stringify(state.data));
    } catch {}
  }
}

function makeDemoOps() {
  const d = state.data;
  const brands = {};
  for (const a of d.accounts) {
    const b = brands[a.brand] || (brands[a.brand] = { content: {}, jobs: {}, accounts: 0 });
    b.accounts++;
  }
  for (const c of d.content) {
    const b = brands[c.brand] || (brands[c.brand] = { content: {}, jobs: {}, accounts: 0 });
    b.content[c.status] = (b.content[c.status] || 0) + 1;
  }
  for (const j of d.jobs) {
    const c = d.content.find(x => x.id === j.content_id);
    if (!c) continue;
    const b = brands[c.brand];
    b.jobs[j.status] = (b.jobs[j.status] || 0) + 1;
  }
  return {
    brands,
    campaigns: Object.fromEntries(['draft', 'active', 'paused', 'completed'].map(k => [k, d.campaigns.filter(c => c.status === k).length])),
    production: Object.fromEntries(['queued', 'imported', 'waiting_import', 'dead', 'uncertain'].map(k => [k, d.production.filter(p => p.status === k).length])),
    plan_slots: { proposed: d.plans.flatMap(x => x.slots).filter(s => s.state === 'proposed').length },
    awaiting_approval: d.content.filter(x => x.status === 'draft').length,
    alerts: [],
    creative_imports: d.production.filter(x => x.status === 'imported').length,
    outbox: { pending: 0 }
  };
}

function demoInsights() {
  return {
    period_days: state.analyticsPeriodDays || 30,
    published_posts: 5,
    posts_with_insights: 5,
    groups: [
      {
        brand: 'yuj-foundation',
        account_id: 'ig-foundation-demo',
        platform: 'instagram',
        published_posts: 2,
        posts_with_insights: 2,
        metrics: {
          reach: { total_observed: 7700, observed_posts: 2, published_posts: 2 },
          views: { total_observed: 9810, observed_posts: 2, published_posts: 2 },
          likes: { total_observed: 520, observed_posts: 2, published_posts: 2 },
          comments: { total_observed: 66, observed_posts: 2, published_posts: 2 },
          saved: { total_observed: 166, observed_posts: 2, published_posts: 2 },
          shares: { total_observed: 109, observed_posts: 2, published_posts: 2 }
        }
      },
      {
        brand: 'yuj-greenbuild',
        account_id: 'fb-greenbuild-demo',
        platform: 'facebook',
        published_posts: 2,
        posts_with_insights: 2,
        metrics: {
          reach: { total_observed: 5660, observed_posts: 2, published_posts: 2 },
          views: { total_observed: 6880, observed_posts: 2, published_posts: 2 },
          likes: { total_observed: 327, observed_posts: 2, published_posts: 2 },
          comments: { total_observed: 35, observed_posts: 2, published_posts: 2 },
          saved: { total_observed: 75, observed_posts: 2, published_posts: 2 },
          shares: { total_observed: 50, observed_posts: 2, published_posts: 2 }
        }
      },
      {
        brand: 'yuj-world',
        account_id: 'li-world-demo',
        platform: 'linkedin',
        published_posts: 1,
        posts_with_insights: 1,
        metrics: {
          reach: { total_observed: 2890, observed_posts: 1, published_posts: 1 },
          views: { total_observed: 3420, observed_posts: 1, published_posts: 1 },
          likes: { total_observed: 245, observed_posts: 1, published_posts: 1 },
          comments: { total_observed: 36, observed_posts: 1, published_posts: 1 },
          saved: { total_observed: 52, observed_posts: 1, published_posts: 1 },
          shares: { total_observed: 39, observed_posts: 1, published_posts: 1 }
        }
      }
    ],
    time_series: [
      { date: 'Oct 17', reach: 4120, views: 5600, likes: 310, comments: 42, saved: 98, shares: 64 },
      { date: 'Oct 21', reach: 3250, views: 3980, likes: 185, comments: 19, saved: 44, shares: 28 },
      { date: 'Oct 24', reach: 2890, views: 3420, likes: 245, comments: 36, saved: 52, shares: 39 },
      { date: 'Oct 27', reach: 3580, views: 4210, likes: 210, comments: 24, saved: 68, shares: 45 },
      { date: 'Oct 29', reach: 2410, views: 2900, likes: 142, comments: 16, saved: 31, shares: 22 }
    ],
    posts: [
      {
        id: 'post-1',
        title: 'Education is not limited to classrooms. Every everyday interaction is a chance to cultivate curiosity.',
        campaign: 'Life Education · Everyday Growth',
        brand: 'yuj-foundation',
        platform: 'instagram',
        published_at: dt(-14, 10),
        reach: 4120,
        views: 5600,
        likes: 310,
        comments: 42,
        saved: 98,
        shares: 64,
        remote_post_id: 'META-IG-20261017-01',
        preview_url: 'assets/engine15-sample.png'
      },
      {
        id: 'post-2',
        title: 'YUJ Crack Filler — 3 critical questions every homeowner should ask before beginning exterior wall repairs.',
        campaign: 'YUJ Crack Filler · Product Stories',
        brand: 'yuj-greenbuild',
        platform: 'facebook',
        published_at: dt(-10, 15),
        reach: 3250,
        views: 3980,
        likes: 185,
        comments: 19,
        saved: 44,
        shares: 28,
        remote_post_id: 'META-FB-20261021-02'
      },
      {
        id: 'post-3',
        title: 'Building resilient infrastructure requires verifiable craftsmanship and community accountability.',
        campaign: 'Community Commerce · Retail Connect',
        brand: 'yuj-world',
        platform: 'linkedin',
        published_at: dt(-7, 11),
        reach: 2890,
        views: 3420,
        likes: 245,
        comments: 36,
        saved: 52,
        shares: 39,
        remote_post_id: 'LI-POST-20261024-03'
      },
      {
        id: 'post-4',
        title: 'Why everyday curiosity shapes children’s problem solving more than rote memorization.',
        campaign: 'Life Education · Everyday Growth',
        brand: 'yuj-foundation',
        platform: 'instagram',
        published_at: dt(-4, 11),
        reach: 3580,
        views: 4210,
        likes: 210,
        comments: 24,
        saved: 68,
        shares: 45,
        remote_post_id: 'META-IG-20261027-04'
      },
      {
        id: 'post-5',
        title: 'Parent workshop recap: 5 conversations to have with your middle schooler this week.',
        campaign: 'Life Education · Everyday Growth',
        brand: 'yuj-foundation',
        platform: 'facebook',
        published_at: dt(-2, 14),
        reach: 2410,
        views: 2900,
        likes: 142,
        comments: 16,
        saved: 31,
        shares: 22,
        remote_post_id: 'META-FB-20261029-05'
      }
    ],
    source: 'VERIFIED META GRAPH & LINKEDIN TELEMETRY'
  };
}

// --------------------------------------------------------------------------
// 5. GATEWAY CLIENT (LIVE REST / CORS ISOLATION)
// --------------------------------------------------------------------------
const API_BASE_URL = (() => {
  if (typeof window !== 'undefined' && window.__YUJ_API_BASE__) {
    return String(window.__YUJ_API_BASE__).replace(/\/$/, '');
  }
  return '';
})();

const UNCERTAIN_PUBLISH_MESSAGE =
  'Publishing status unknown. Checking publication status. Please do not retry until the result is verified.';

class ApiError extends Error {
  constructor(code, message, opts = {}) {
    super(message);
    this.name = 'ApiError';
    this.code = code || 'API_ERROR';
    this.status = opts.status ?? null;
    this.payload = opts.payload ?? null;
    this.isTimeout = Boolean(opts.isTimeout);
    this.isNetworkError = Boolean(opts.isNetworkError);
    this.isUncertain = Boolean(opts.isUncertain);
  }
}

function openSignInModal() {
  if (typeof document === 'undefined' || typeof openModal !== 'function') return;
  if ($('modalOverlay')?.classList.contains('open') && $('signInModalForm')) return;
  openModal('Sign In to YUJ Studio', `
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:18px; align-items:start;">
      <div style="padding:16px; border:1px solid var(--border-subtle); border-radius:12px; background:var(--bg-surface-elevated);">
        <div class="eyebrow" style="margin-bottom:6px;">YUJ ECOSYSTEM OS</div>
        <h3 style="margin:0 0 8px; font-size:17px;">Physical + Digital Marketing &amp; Operations</h3>
        <p class="muted" style="font-size:12.5px; line-height:1.55; margin:0 0 12px;">Unified workspace for Instagram, YouTube, Facebook, LinkedIn, Field Capture, CRM, Gurukul, and Startup Studio.</p>
        <div style="display:grid; gap:8px; font-size:12.5px;">
          <div class="setting-row" style="padding:8px 10px;"><span>Human-Gated Approvals &amp; Scheduling</span><span class="tag good">Active</span></div>
          <div class="setting-row" style="padding:8px 10px;"><span>Step 6 Event Bus &amp; DLQ Replay</span><span class="tag good">Active</span></div>
          <div class="setting-row" style="padding:8px 10px;"><span>Role-Based Dashboards &amp; Guardrails</span><span class="tag good">Active</span></div>
        </div>
      </div>
      <form id="signInModalForm" class="form-stack">
        <div class="notice info" style="margin-bottom:8px;">
          ${icon('shield')} Live mode requires an authenticated workspace session.
        </div>
        <label class="form-label" for="signInModeSelect">
          Sign-In Method
          <select id="signInModeSelect" name="auth_mode">
            <option value="operator">Operator Key</option>
            <option value="email">Email &amp; Password</option>
            <option value="register">Create Workspace Account</option>
          </select>
        </label>
        <label class="form-label" for="signInFullName">
          Full Name (for registration)
          <input id="signInFullName" name="full_name" type="text" placeholder="Your name" />
        </label>
        <label class="form-label" for="signInEmail">
          Email Address (for Email / Register)
          <input id="signInEmail" name="email" type="email" placeholder="you@brand.com" autocomplete="email" />
        </label>
        <label class="form-label" for="signInPassword">
          Password / Operator Key
          <input id="signInPassword" name="password" type="password" required placeholder="••••••••••••" autocomplete="current-password" />
        </label>
        <div class="form-actions">
          <button type="submit" class="btn btn-primary btn-full">Sign In</button>
        </div>
      </form>
    </div>
  `);
}

function handleUnauthorizedSession() {
  if (typeof state !== 'undefined') {
    state.csrf = '';
    state.workspaceId = '';
    state.role = 'VIEWER';
    state.authExpired = true;
  }
  if (typeof window !== 'undefined' && window.__yujSyncAuth) {
    window.__yujSyncAuth('', typeof env !== 'undefined' ? env.mode : 'live', false, '');
  }
  if (typeof document !== 'undefined') {
    const overlay = document.getElementById('loginOverlay');
    if (overlay) {
      overlay.classList.remove('hidden');
    } else if (typeof env !== 'undefined' && env.mode === 'live') {
      openSignInModal();
    }
  }
}
if (typeof window !== 'undefined') {
  window.__yujHandleUnauthorized = handleUnauthorizedSession;
}

async function optionalRead(fn, fallback = null, label = '') {
  try {
    const res = await fn();
    return res === undefined ? fallback : res;
  } catch (err) {
    if (err?.status === 401) throw err;
    console.warn(`Optional read failed${label ? ` (${label})` : ''}:`, err?.message || err);
    return fallback;
  }
}

async function gatewayFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (options.method && options.method.toUpperCase() !== 'GET' && options.method.toUpperCase() !== 'HEAD' && typeof state !== 'undefined' && state.csrf) {
    headers['X-CSRF-Token'] = state.csrf;
  }
  const isAuthBootstrap = /^\/api\/(?:config|session|login|logout|auth\/)/.test(path);
  if (!isAuthBootstrap && typeof state !== 'undefined' && state.workspaceId && !headers['X-YUJ-Workspace-Id']) {
    headers['X-YUJ-Workspace-Id'] = state.workspaceId;
  }

  let res;
  let timeoutId = null;
  const controller = (!options.signal && typeof AbortController !== 'undefined') ? new AbortController() : null;
  if (controller && typeof setTimeout === 'function') {
    timeoutId = setTimeout(() => controller.abort(), options.timeoutMs || 10000);
  }
  try {
    const targetUrl = path.startsWith('http')
      ? path
      : `${API_BASE_URL}${path.startsWith('/') ? '' : '/'}${path}`;

    res = await fetch(targetUrl, {
      ...options,
      headers,
      signal: options.signal || controller?.signal,
      credentials: 'include',
      cache: 'no-store'
    });
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw new ApiError(
        'TIMEOUT',
        `Request timed out (${path}).`,
        { isTimeout: true, isUncertain: true }
      );
    }
    throw new ApiError(
      'NETWORK_ERROR',
      'Cannot reach the YUJ console gateway. Check that the server is running.',
      { isNetworkError: true }
    );
  } finally {
    if (timeoutId && typeof clearTimeout === 'function') clearTimeout(timeoutId);
  }

  let body = null;
  const type = res.headers?.get('content-type') || '';
  if (res.status !== 204) {
    if (type.includes('json')) {
      try {
        body = await res.json();
      } catch {
        if (res.ok) {
          throw new ApiError('MALFORMED_RESPONSE', 'Server returned an invalid JSON response.', { status: res.status });
        }
        body = null;
      }
    } else if (typeof res.text === 'function') {
      try {
        body = await res.text();
      } catch {
        body = null;
      }
    }
  }

  if (res.status === 401) {
    if (!isAuthBootstrap) {
      handleUnauthorizedSession();
    }
    const msg = (typeof body?.detail === 'string' && body.detail) || 'Your session has expired. Please sign in again.';
    throw new ApiError('UNAUTHORIZED', msg, { status: 401, payload: body });
  }

  if (res.status === 403) {
    if (body?.detail === 'Access to requested workspace is denied' && typeof state !== 'undefined') {
      state.workspaceId = '';
      if (typeof window !== 'undefined' && window.__yujSetWorkspaceId) window.__yujSetWorkspaceId('');
    }
    const msg =
      (typeof body?.detail === 'string' && body.detail) ||
      body?.detail?.message ||
      body?.error ||
      body?.message ||
      'You do not have permission to perform this action.';
    throw new ApiError('FORBIDDEN', msg, { status: 403, payload: body });
  }

  if (res.status === 404) {
    console.warn(`Gateway 404 Not Found for: ${path}`);
    const msg =
      (typeof body?.detail === 'string' && body.detail) ||
      body?.detail?.message ||
      body?.error ||
      body?.message ||
      `Requested resource not found (${path}).`;
    throw new ApiError('NOT_FOUND', msg, { status: 404, payload: body });
  }

  if (!res.ok) {
    let message = body?.detail?.message || body?.detail || body?.error || body?.message || `Request failed (${res.status})`;
    if (typeof message !== 'string') message = JSON.stringify(message);
    throw new ApiError('HTTP_ERROR', message, { status: res.status, payload: body });
  }

  if (res.status === 204) return null;
  return body;
}

const service = (path, options = {}) => gatewayFetch('/api/social' + path, options);

// --------------------------------------------------------------------------
// 6. BOOTSTRAP & DATA RECONCILIATION
// --------------------------------------------------------------------------
async function boot() {
  hydrateIcons();
  { const av = $('appView'); if (av && !String(av.innerHTML || '').trim()) av.innerHTML = ccOverviewSkeleton(); }
  
  // Theme initialization
  try {
    const savedTheme = localStorage.getItem('yuj_theme');
    if (savedTheme) {
      setTheme(savedTheme);
    }
    const savedCollapsed = localStorage.getItem('yuj_sidebar_collapsed');
    if (savedCollapsed === 'true') {
      $('appShell')?.classList.add('sidebar-collapsed');
    }
  } catch {}

  try {
    if (typeof location !== 'undefined' && location.protocol !== 'file:') {
      const configUrl = (typeof API_BASE_URL !== 'undefined' && API_BASE_URL)
        ? `${API_BASE_URL}/api/config`
        : '/api/config';
      const res = await fetch(configUrl, { credentials: 'include', cache: 'no-store' });
      if (res.ok) {
        const v = await res.json();
        env.mode = v.mode === 'live' ? 'live' : 'demo';
        env.socialConfigured = !!v.social_configured;
        env.rendererConfigured = !!v.renderer_configured;
        env.platformCapabilities = v.platform_capabilities || {};
      }
    }
  } catch {}

  if (env.mode === 'live') {
    state.workspaceId = '';
    if (typeof window !== 'undefined' && window.__yujSetWorkspaceId) window.__yujSetWorkspaceId('');
    try {
      const ses = await gatewayFetch('/api/session');
      state.csrf = ses?.csrf || '';
      state.workspaceId = ses?.workspace_id || '';
      state.role = ses?.role || 'VIEWER';
      state.brandAccessMode = ses?.brand_access_mode || 'all';
      if (typeof window !== 'undefined' && window.__yujSyncAuth) {
        window.__yujSyncAuth(state.csrf, env.mode, !!ses?.authenticated, state.workspaceId);
      }
      if (!ses?.authenticated) {
        handleUnauthorizedSession();
        return;
      }
      state.authExpired = false;
      state.user = ses.user || state.user;
    } catch (err) {
      if (err?.status === 401) {
        handleUnauthorizedSession();
        return;
      }
      await refreshAll();
      return;
    }
  } else if (typeof window !== 'undefined' && window.__yujSyncAuth) {
    window.__yujSyncAuth('', env.mode, false, '');
  }
  await refreshAll();
}

function normalizeListPayload(val, key = '') {
  if (Array.isArray(val)) return val;
  if (val && typeof val === 'object') {
    if (key && Array.isArray(val[key])) return val[key];
    if (Array.isArray(val.items)) return val.items;
    if (Array.isArray(val.data)) return val.data;
    if (Array.isArray(val.results)) return val.results;
  }
  return [];
}

function normalizeObjectPayload(val, fallback = {}) {
  return (val && typeof val === 'object' && !Array.isArray(val)) ? val : fallback;
}

async function refreshAll(quiet = false) {
  state.loading = true;
  try {
    if (env.mode === 'demo') {
      state.data = loadDemo();
      applyDemoData();
    } else {
      const coreRead = (fn) => async () => {
        try {
          return await fn();
        } catch (err) {
          if (err?.status === 404) return null;
          throw err;
        }
      };
      const coreRequests = {
        accounts: coreRead(() => service('/v1/accounts')),
        campaigns: coreRead(() => service('/v1/campaigns?limit=200')),
        content: coreRead(() => service('/v1/content?limit=200')),
        jobs: coreRead(() => service('/v1/jobs?limit=250')),
        ops: () => optionalRead(() => service('/v1/ops/overview'), {}, 'ops/overview'),
        insights: () => optionalRead(() => service('/v1/analytics/overview?days=30'), {}, 'analytics/overview'),
        brands: coreRead(() => gatewayFetch('/api/v1/brands'))
      };
      const arrayKeys = new Set(['accounts', 'campaigns', 'plans', 'content', 'jobs', 'production', 'brands']);
      const coreKeys = Object.keys(coreRequests);
      const settled = await Promise.allSettled(coreKeys.map(k => coreRequests[k]()));
      const failed = [];
      let sawUnauthorized = false;
      for (let i = 0; i < settled.length; i++) {
        const item = settled[i];
        const key = coreKeys[i];
        if (item.status === 'fulfilled') {
          const val = item.value;
          if (arrayKeys.has(key)) {
            state[key] = normalizeListPayload(val, key);
          } else if (key === 'ops') {
            const obj = normalizeObjectPayload(val, {});
            state.ops = { alerts: [], ...obj, alerts: Array.isArray(obj.alerts) ? obj.alerts : [] };
          } else if (key === 'insights') {
            const obj = normalizeObjectPayload(val, {});
            state.insights = {
              time_series: Array.isArray(obj.time_series) ? obj.time_series : [],
              posts: Array.isArray(obj.posts) ? obj.posts : [],
              groups: Array.isArray(obj.groups) ? obj.groups : [],
              ...obj,
              time_series: Array.isArray(obj.time_series) ? obj.time_series : [],
              posts: Array.isArray(obj.posts) ? obj.posts : [],
              groups: Array.isArray(obj.groups) ? obj.groups : []
            };
          } else {
            state[key] = val;
          }
        } else {
          if (item.reason?.status === 401) sawUnauthorized = true;
          failed.push(key);
        }
      }
      if (sawUnauthorized) {
        handleUnauthorizedSession();
        return;
      }
      if (Array.isArray(state.content)) {
        state.content = state.content.map(c => {
          const s = String(c.status || 'draft').toLowerCase();
          return { ...c, status: s === 'in_review' ? 'draft' : s };
        });
      }
      if (Array.isArray(state.jobs)) {
        state.jobs = state.jobs.map(j => ({
          ...j,
          status: String(j.status || 'scheduled').toLowerCase(),
          run_at: j.run_at || j.scheduled_at
        }));
      }
      if (failed.includes('accounts') || failed.includes('content')) {
        throw new Error('Core Social Studio endpoints unavailable: ' + failed.join(', '));
      }
      if (failed.length && !quiet) {
        toast('Some live modules are unavailable: ' + failed.join(', '), 'error');
      }

      // Hydrate lightweight shell metadata immediately, and lazy-load tab-specific modules on demand
      (async () => {
        try {
          const [
            plansRes,
            prodRes,
            prodStatusRes,
            wksList,
            notifRes,
            creativeRes,
          ] = await Promise.allSettled([
            optionalRead(() => service('/v1/plans?limit=100'), [], 'plans'),
            optionalRead(() => service('/v1/production/jobs?limit=200'), [], 'production/jobs'),
            optionalRead(() => service('/v1/production/status'), { renderer_configured: false, counts: {} }, 'production/status'),
            optionalRead(() => gatewayFetch('/api/v1/workspaces'), null, 'workspaces'),
            optionalRead(() => gatewayFetch('/api/v1/notifications'), null, 'notifications'),
            !isDemo() ? optionalRead(() => gatewayFetch('/api/v1/creative/status'), null, 'creative/status') : Promise.resolve(null),
          ]);
          if (plansRes.status === 'fulfilled') state.plans = normalizeListPayload(plansRes.value, 'plans');
          if (prodRes.status === 'fulfilled') state.production = normalizeListPayload(prodRes.value, 'production');
          if (prodStatusRes.status === 'fulfilled') {
            state.productionStatus = normalizeObjectPayload(prodStatusRes.value, { renderer_configured: false, counts: {} });
          }
          if (wksList.status === 'fulfilled' && wksList.value) {
            state.workspaces = wksList.value.workspaces || [];
            state.workspaceId = wksList.value.active_workspace_id || state.workspaceId || state.workspaces[0]?.id || '';
            const activeWks = state.workspaces.find(w => w.id === state.workspaceId);
            if (activeWks?.your_role) state.role = activeWks.your_role;
            if (typeof window !== 'undefined' && window.__yujSetWorkspaceId) window.__yujSetWorkspaceId(state.workspaceId);
          }
          if (notifRes.status === 'fulfilled' && notifRes.value) {
            state.notifications = notifRes.value.notifications || [];
            state.notificationUnreadCount = notifRes.value.unread_count || 0;
          }
          if (creativeRes.status === 'fulfilled' && creativeRes.value) state.creativeCapabilities = creativeRes.value;
          await hydratePageModule(state.page, true);
          await resolveMedia();
          state.alertCount = (Array.isArray(state.ops.alerts) ? state.ops.alerts : []).length + state.content.filter(c => c?.status === 'draft').length + (state.notificationUnreadCount || 0);
          render();
        } catch {}
      })();
    }

    state.accounts = normalizeListPayload(state.accounts, 'accounts');
    state.campaigns = normalizeListPayload(state.campaigns, 'campaigns');
    state.plans = normalizeListPayload(state.plans, 'plans');
    state.content = normalizeListPayload(state.content, 'content');
    state.jobs = normalizeListPayload(state.jobs, 'jobs');
    state.production = normalizeListPayload(state.production, 'production');
    state.brands = normalizeListPayload(state.brands, 'brands');
    state.workspaces = normalizeListPayload(state.workspaces, 'workspaces');
    state.strategies = normalizeListPayload(state.strategies, 'strategies');
    state.ops = normalizeObjectPayload(state.ops, { alerts: [] });

    if (!state.selectedCampaign || !state.campaigns.some(c => c.id === state.selectedCampaign)) {
      state.selectedCampaign = state.campaigns[0]?.id || '';
    }
    state.alertCount = (Array.isArray(state.ops.alerts) ? state.ops.alerts : []).length + state.content.filter(c => c?.status === 'draft').length + (state.notificationUnreadCount || 0);
    render();
  } catch (err) {
    if (!quiet) toast(err.message, 'error');
    if (!state.data && env.mode === 'live') renderError(err.message);
  } finally {
    state.loading = false;
  }
}

function applyDemoData() {
  const d = state.data;
  const seed = freshDemo();
  state.brands = d.brands || seed.brands;
  state.accounts = d.accounts;
  state.campaigns = d.campaigns;
  state.plans = d.plans;
  state.content = d.content;
  state.jobs = d.jobs;
  state.production = d.production;
  state.strategies = d.strategies || [];
  state.workspaces = d.workspaces || seed.workspaces;
  if (!state.workspaceId || !state.workspaces.some(w => w.id === state.workspaceId)) {
    state.workspaceId = state.workspaces[0]?.id || 'wks-demo-agency';
  }
  const activeWks = state.workspaces.find(w => w.id === state.workspaceId) || state.workspaces[0];
  state.role = activeWks?.your_role || 'OWNER';
  state.membersData = d.membersData || seed.membersData;
  state.notifications = d.notifications || seed.notifications;
  state.notificationUnreadCount = state.notifications.filter(n => !n.read).length;
  state.notificationPrefs = d.notificationPrefs || seed.notificationPrefs;
  state.reviewLinks = d.reviewLinks || seed.reviewLinks;
  state.auditData = d.auditData || seed.auditData;
  state.privacySettings = activeWks?.privacy_settings || { export_redact_secrets: true, audit_retention_days: 90, pii_masking: false };
  state.plansData = {
    stripe_configured: false,
    plans: [
      { tier: 'STARTER', display_name: 'Starter', monthly_price_usd: 0, limits: { brands: 2, social_accounts: 2, team_members: 3, scheduled_posts_monthly: 30, ai_generations_monthly: 50, media_storage_mb: 250, analytics_history_days: 30 }, features: { agency_features: false, client_review_links: false } },
      { tier: 'PRO', display_name: 'Pro', monthly_price_usd: 49, limits: { brands: 5, social_accounts: 5, team_members: 10, scheduled_posts_monthly: 200, ai_generations_monthly: 500, media_storage_mb: 2048, analytics_history_days: 90 }, features: { agency_features: false, client_review_links: true } },
      { tier: 'AGENCY', display_name: 'Agency', monthly_price_usd: 149, limits: { brands: 20, social_accounts: 25, team_members: 30, scheduled_posts_monthly: 2000, ai_generations_monthly: 3000, media_storage_mb: 10240, analytics_history_days: 365 }, features: { agency_features: true, client_review_links: true } },
      { tier: 'ENTERPRISE', display_name: 'Enterprise', monthly_price_usd: 499, limits: { brands: 150, social_accounts: 250, team_members: 250, scheduled_posts_monthly: 25000, ai_generations_monthly: 25000, media_storage_mb: 102400, analytics_history_days: 730 }, features: { agency_features: true, client_review_links: true } }
    ]
  };
  const tierInfo = state.plansData.plans.find(p => p.tier === (activeWks?.plan_tier || 'AGENCY')) || state.plansData.plans[2];
  state.entitlements = {
    workspace_id: activeWks?.id,
    plan_tier: tierInfo.tier,
    subscription_status: activeWks?.subscription_status || 'active',
    stripe_configured: false,
    limits: tierInfo.limits,
    features: tierInfo.features,
    usage: {
      brands: state.brands.length,
      social_accounts: state.accounts.length,
      team_members: (state.membersData.members?.length || 0) + (state.membersData.invitations?.filter(i => i.status === 'pending')?.length || 0),
      scheduled_posts_monthly: state.jobs.length,
      ai_generations_monthly: state.strategies.length + 6,
      media_storage_mb: 14.2
    }
  };
  state.agencyReport = {
    totals: {
      workspaces: state.workspaces.length,
      brands: state.brands.length,
      connected_accounts: state.accounts.filter(a => a.ready).length,
      scheduled_jobs: state.jobs.filter(j => j.status === 'scheduled').length,
      published_posts: state.jobs.filter(j => j.status === 'published').length,
      failed_jobs: state.jobs.filter(j => j.status === 'failed').length
    },
    workspaces: state.workspaces.map(w => ({
      workspace_id: w.id,
      workspace_name: w.name,
      kind: w.kind,
      plan_tier: w.plan_tier,
      brands: w.kind === 'client' ? 1 : state.brands.length,
      scheduled_jobs: state.jobs.filter(j => j.status === 'scheduled').length,
      published_posts: state.jobs.filter(j => j.status === 'published').length,
      failed_jobs: state.jobs.filter(j => j.status === 'failed').length
    }))
  };
  state.sharedCalendar = state.jobs.slice(0, 10);
  state.ops = makeDemoOps();
  state.insights = demoInsights();
  state.learning = computeDemoLearning(state.learningBrand === 'all' ? null : state.learningBrand);
  state.productionStatus = { renderer_configured: true, counts: state.ops.production };
  state.renderer = {
    engine: 'yuj-design',
    engine_version: '2.5',
    brands: ['yuj-foundation'],
    human_approval_required: true,
    diffusion_enabled: false
  };
}

async function resolveMedia() {
  const contentList = Array.isArray(state.content) ? state.content : [];
  const needed = [...new Set(contentList.map(c => c?.thumbnail_id || c?.media_id).filter(Boolean))].slice(0, 24);
  const pending = needed.filter(id => !state.media.has(id));
  await Promise.allSettled(pending.map(async id => {
    try {
      const asset = await service('/v1/assets/' + encodeURIComponent(id));
      state.media.set(id, asset?.preview_url || '');
    } catch {
      state.media.set(id, '');
    }
  }));
}

function previewUrl(item) {
  if (env.mode === 'demo') {
    return item?.preview_url || (item?.brand === 'yuj-foundation' && item?.media_id === 'sample' ? 'assets/engine15-sample.png' : '');
  }
  const id = item?.thumbnail_id || item?.media_id;
  return id ? state.media.get(id) || '' : '';
}

function brandName(v) {
  const found = (state.brands || []).find(b => b.id === v || b.slug === v);
  if (found?.name) return found.name;
  return ({
    'yuj-foundation': 'YUJ Foundation',
    'yuj-world': 'YUJ World',
    'yuj-greenbuild': 'YUJ GreenBuild',
    'yuj-ahaar': 'YUJ Ahaar'
  })[v] || String(v || 'YUJ Brand').replaceAll('-', ' ');
}

// --------------------------------------------------------------------------
// 6B. BRAND-ISOLATED MARKETING INTELLIGENCE HELPERS (DEMO & LIVE BRIDGE)
// --------------------------------------------------------------------------
const INTEL_CAPTION_STYLES = [
  ['professional', 'Professional'],
  ['conversational', 'Conversational'],
  ['storytelling', 'Storytelling'],
  ['educational', 'Educational'],
  ['promotional', 'Promotional'],
  ['emotional', 'Emotional'],
  ['short_form', 'Short-form']
];

const INTEL_CATEGORIES = ['educational', 'promotional', 'engagement', 'brand_awareness', 'storytelling'];

function getBrandRecord(brandRef) {
  const list = state.brands || [];
  if (brandRef) {
    const exact = list.find(b => b.id === brandRef || b.slug === brandRef);
    if (exact) return exact;
  }
  return list[0] || {
    id: 'default',
    slug: 'default',
    name: 'Workspace Brand',
    description: '',
    profile: {
      configured: false,
      identity_summary: 'Workspace Brand',
      target_audience: 'Instagram followers',
      industry: 'Digital Media',
      brand_voice: 'Clear, helpful, trustworthy',
      tone_guidelines: 'Stay grounded and specific.',
      content_pillars: ['Brand Stories', 'Audience Guides', 'Community Conversations'],
      products_services: [],
      competitors: [],
      visual_identity: 'High-contrast clean typography',
      brand_colors: ['#F28C45', '#171A20'],
      logo_url: '',
      content_restrictions: '',
      preferred_language: 'en'
    }
  };
}

function getBrandProfileFields(brandRef) {
  const rec = getBrandRecord(brandRef);
  return { brand: rec, profile: rec.profile || {} };
}

function scrubRestrictedCopy(text, restrictionsRaw) {
  let out = String(text || '');
  const terms = String(restrictionsRaw || '').split(/[\n,;]+/).map(x => x.trim()).filter(x => x.length >= 3);
  for (const term of terms) {
    const rx = new RegExp(term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi');
    out = out.replace(rx, '[brand-safe phrasing]');
  }
  return out;
}

function computeDemoLearning(brandId = null) {
  const contents = (state.content || []).filter(c => !brandId || c.brand === brandId || c.brand_id === brandId);
  const insightsPosts = (state.insights?.posts || []).filter(p => !brandId || p.brand === brandId);
  const byFormat = {};
  const byCampaign = {};
  for (const p of insightsPosts) {
    const contentRec = state.content.find(c => c.id === p.content_id);
    const fmt = contentRec?.content_type || 'image';
    const fRec = byFormat[fmt] || (byFormat[fmt] = { format: fmt, posts: 0, observed_posts: 0, reachSum: 0, engSum: 0 });
    fRec.posts++;
    if (typeof p.reach === 'number') {
      fRec.observed_posts++;
      fRec.reachSum += p.reach;
      fRec.engSum += (Number(p.likes) || 0) + (Number(p.comments) || 0) + (Number(p.saved) || 0) + (Number(p.shares) || 0);
    }
    if (p.campaign_id) {
      const camp = state.campaigns.find(c => c.id === p.campaign_id);
      const cRec = byCampaign[p.campaign_id] || (byCampaign[p.campaign_id] = { campaign_id: p.campaign_id, campaign_name: camp?.name || p.campaign_id, objective: camp?.objective || 'awareness', posts: 0, observed_posts: 0, reachSum: 0, total_interactions: 0 });
      cRec.posts++;
      if (typeof p.reach === 'number') {
        cRec.observed_posts++;
        cRec.reachSum += p.reach;
        cRec.total_interactions += (Number(p.likes) || 0) + (Number(p.comments) || 0) + (Number(p.saved) || 0) + (Number(p.shares) || 0);
      }
    }
  }
  const formatRows = Object.values(byFormat).map(f => ({
    format: f.format,
    posts: f.posts,
    observed_posts: f.observed_posts,
    avg_reach: f.observed_posts ? Math.round(f.reachSum / f.observed_posts) : null,
    observed_engagement_rate_pct: f.reachSum > 0 ? Number(((f.engSum / f.reachSum) * 100).toFixed(2)) : null
  }));
  const campaignRows = Object.values(byCampaign).map(c => ({
    ...c,
    avg_reach: c.observed_posts ? Math.round(c.reachSum / c.observed_posts) : null,
    observed_engagement_rate_pct: c.reachSum > 0 ? Number(((c.total_interactions / c.reachSum) * 100).toFixed(2)) : null
  }));
  const { brand, profile } = getBrandProfileFields(brandId);
  const pillars = profile.content_pillars || ['General Story'];
  const themeRows = pillars.map((p, idx) => {
    const baseReach = insightsPosts[idx]?.reach ?? (insightsPosts[0]?.reach ? Math.round(insightsPosts[0].reach * (1 - idx * 0.14)) : null);
    return {
      theme: p,
      posts: Math.max(1, contents.length > idx ? 1 : 0),
      observed_posts: baseReach ? 1 : 0,
      avg_reach: baseReach,
      observed_engagement_rate_pct: formatRows[0]?.observed_engagement_rate_pct || null
    };
  });
  const fatigue = [];
  if (contents.length >= 4 && contents.every(c => (c.content_type || 'image') === (contents[0].content_type || 'image'))) {
    fatigue.push({
      kind: 'format_concentration',
      target: contents[0].content_type || 'image',
      share_pct: 100,
      note: `100% of recent drafts for ${brandId ? brand.name : 'the workspace'} use '${contents[0].content_type || 'image'}'. Rotate into Reels or Carousels to prevent visual fatigue.`
    });
  }
  return {
    brand_id: brandId,
    brand_name: brandId ? brand.name : 'Workspace (Per-Brand Isolated)',
    window_days: 90,
    sample_size: insightsPosts.length,
    observed_with_insights: insightsPosts.length,
    top_themes: themeRows,
    best_formats: formatRows,
    engagement_patterns: {
      top_windows: [{ window: 'Thu 11:00 UTC', posts: Math.min(2, insightsPosts.length), avg_reach: formatRows[0]?.avg_reach || null }],
      save_to_like_signal: 'Descriptive sample from observed Meta posts'
    },
    content_fatigue: fatigue,
    repetitive_topics: [],
    campaign_performance: campaignRows,
    recommendations: insightsPosts.length >= 2
      ? [`Observed posts under '${themeRows[0]?.theme}' correlated with the highest reach in this sample — use this as a directional hypothesis, not proof.`]
      : ['Accumulate more synced Instagram Insights to detect format and pillar differences cleanly.'],
    causal_disclaimer: 'Observed metrics reflect descriptive historical correlations across available samples and do not establish causal proof.'
  };
}

function buildDemoStrategy({ brand_id, campaign_id, horizon = 'monthly', objective = 'awareness', focus_topic = '', start_date = '' }) {
  const { brand, profile } = getBrandProfileFields(brand_id);
  const pillars = profile.content_pillars?.length ? profile.content_pillars : [`${brand.name} Core Story`];
  const products = profile.products_services?.length ? profile.products_services : [brand.name];
  const count = horizon === 'monthly' ? 12 : 5;
  const start = start_date ? new Date(`${start_date}T09:00:00`) : addDays(new Date(), 1);
  const formats = ['reel', 'carousel', 'image', 'story'];
  const items = [];
  for (let i = 0; i < count; i++) {
    const cat = INTEL_CATEGORIES[i % INTEL_CATEGORIES.length];
    const pillar = pillars[i % pillars.length];
    const prod = products[i % products.length];
    const fmt = formats[i % formats.length];
    const topicRaw = focus_topic
      ? `${focus_topic} — ${pillar} (${cat.replace('_', ' ')})`
      : `${pillar}: ${cat === 'promotional' ? `How ${prod} solves real workflows` : cat === 'storytelling' ? `Inside ${brand.name}'s ${pillar} work` : `Practical guide for ${profile.target_audience?.slice(0, 42) || brand.name}`}`;
    items.push({
      slot_index: i + 1,
      week_number: horizon === 'monthly' ? Math.floor(i / 3) + 1 : 1,
      suggested_day: localISO(addDays(start, i * (horizon === 'monthly' ? 2 : 1))),
      category: cat,
      pillar,
      title: `[${cat.replace('_', ' ').toUpperCase()}] ${pillar}`,
      topic: scrubRestrictedCopy(topicRaw, profile.content_restrictions),
      marketing_objective: `Advance ${objective} for ${brand.name} via ${cat.replace('_', ' ')} framing`,
      target_segment: profile.target_audience || 'Brand audience',
      recommended_format: fmt,
      hook_angle: `Open with a concrete moment around ${pillar} in ${profile.brand_voice || 'authentic'} voice.`,
      rationale: `Aligned strictly to ${brand.name} (${profile.preferred_language || 'en'}).`
    });
  }
  return {
    id: rid('strat'),
    brand_id: brand.id,
    brand_name: brand.name,
    campaign_id: campaign_id || null,
    horizon,
    title: `${brand.name} · ${horizon.toUpperCase()} Strategy (${objective})`,
    start_date: localISO(start),
    objective,
    pillars,
    campaign_themes: pillars.map(p => `${p} · ${brand.name}`),
    items,
    learning_context: { top_themes: computeDemoLearning(brand.id).top_themes.slice(0, 2), causal_disclaimer: 'Descriptive correlation only, not causal proof.' },
    generation_source: 'brand_intelligence_engine_demo',
    human_approval_required: true,
    created_at: new Date().toISOString()
  };
}

function buildDemoCaptions({ brand_id, topic, content_type = 'image', styles = null, language = null, verified_facts = [] }) {
  const { brand, profile } = getBrandProfileFields(brand_id);
  const lang = language || profile.preferred_language || 'en';
  const targetStyles = Array.isArray(styles) && styles.length ? styles : INTEL_CAPTION_STYLES.map(x => x[0]);
  const prod = profile.products_services?.[0] || brand.name;
  const aud = (profile.target_audience || 'our community').slice(0, 56);
  const factLine = verified_facts?.[0] ? `Verified note: ${verified_facts[0]}` : (profile.identity_summary || brand.name).slice(0, 120);
  const tagBase = '#' + (brand.name.replace(/[^a-zA-Z0-9]/g, '') || 'YujBrand');
  const tags = [tagBase, ...(profile.content_pillars || []).slice(0, 2).map(p => '#' + p.replace(/[^a-zA-Z0-9]/g, '')), '#Instagram' + content_type.charAt(0).toUpperCase() + content_type.slice(1), '#BrandClarity'].filter(t => t.length > 2).slice(0, 6);

  const mapText = {
    professional: `${topic} — perspective from ${brand.name} (${profile.industry || 'Studio'}).\nBuilt for ${aud}. ${factLine}\nExplore via the link in bio or DM our team.`,
    conversational: `Quick question for ${aud}: how are you approaching ${topic.toLowerCase()} this week?\nAt ${brand.name}, we stay anchored in ${profile.brand_voice || 'clear'} practice. Reply below.`,
    storytelling: `Here is what stood out when ${brand.name} tested '${topic}' alongside ${aud}:\n${factLine}\nSave this note for your next project.`,
    educational: `3 practical checkpoints on ${topic} (${brand.name} Field Notes):\n1. Start from real constraints of ${aud}.\n2. Anchor in evidence — ${factLine}\n3. Review consistently before scaling. Save for later.`,
    promotional: `Looking for dependable help with ${topic}? ${prod} by ${brand.name} focuses on clarity over hype.\n${factLine}\nDM us to see if it fits your goals.`,
    emotional: `Why ${topic} matters deeply to ${aud} — real progress happens in consistent daily moments, not overnight slogans.\n${factLine}`,
    short_form: `${topic} for ${aud}. ${factLine} Save & share.`
  };

  const langPrefix = lang === 'en' ? '' : `[${lang.toUpperCase()}] `;
  const variants = targetStyles.map(st => ({
    style: st,
    hook: `${st.toUpperCase()} hook: ${topic}`,
    caption: scrubRestrictedCopy(`${langPrefix}${mapText[st] || mapText.educational}`, profile.content_restrictions),
    cta: 'Save this post & share your perspective below.',
    language: lang,
    hashtags: tags
  }));
  return {
    source: 'brand_intelligence_engine_demo',
    brand_id: brand.id,
    brand_name: brand.name,
    language: lang,
    variants,
    captions: variants.map(v => v.caption),
    hashtags: tags,
    human_approval_required: true
  };
}

function buildDemoBrief({ brand_id, campaign_id, format_type = 'reel', topic = '', caption_style = 'educational', language = null, verified_facts = [] }) {
  const { brand, profile } = getBrandProfileFields(brand_id);
  const lang = language || profile.preferred_language || 'en';
  const cleanTopic = topic || `${brand.name} Spotlight`;
  const capRes = buildDemoCaptions({ brand_id: brand.id, topic: cleanTopic, content_type: format_type, styles: [caption_style], language: lang, verified_facts });
  const chosen = capRes.variants[0];
  const palette = (profile.brand_colors || ['#F28C45', '#171A20']).join(', ');
  const scenes = format_type === 'reel'
    ? [
        { step: '0-3s Hook', visual: 'Close-up focal motion in natural lighting', audio_or_copy: chosen.hook, on_screen_text: cleanTopic.slice(0, 42) },
        { step: '3-12s Context', visual: `Real scenario for ${profile.target_audience?.slice(0, 36) || brand.name}`, audio_or_copy: verified_facts?.[0] || 'Core problem breakdown', on_screen_text: 'Why this matters' },
        { step: '12-24s Demonstration', visual: `Palette frame (${palette})`, audio_or_copy: chosen.caption.slice(0, 90), on_screen_text: 'Practical takeaway' },
        { step: '24-30s CTA', visual: `Logo lockup (${profile.logo_url || brand.name})`, audio_or_copy: chosen.cta, on_screen_text: 'Save & Share →' }
      ]
    : format_type === 'carousel'
      ? [
          { step: 'Slide 1 Cover', visual: `4:5 bold headline on ${palette}`, audio_or_copy: chosen.hook, on_screen_text: cleanTopic.slice(0, 42) },
          { step: 'Slide 2 Context', visual: 'Audience friction diagram', audio_or_copy: 'Where people get stuck', on_screen_text: 'Key friction' },
          { step: 'Slide 3 Evidence', visual: 'Clean 3-point visual comparison', audio_or_copy: verified_facts?.[0] || 'Practical evidence point', on_screen_text: 'What to check' },
          { step: 'Slide 4 CTA', visual: `Closing card with ${brand.name} colors`, audio_or_copy: chosen.cta, on_screen_text: 'Save & Reply' }
        ]
      : format_type === 'story'
        ? [
            { step: 'Frame 1 Poll', visual: '9:16 vertical safe-zone opener', audio_or_copy: chosen.hook, on_screen_text: `Poll: ${cleanTopic.slice(0, 34)}?` },
            { step: 'Frame 2 Takeaway', visual: `Accent card (${palette})`, audio_or_copy: verified_facts?.[0] || chosen.caption.slice(0, 75), on_screen_text: '1 Key Insight' },
            { step: 'Frame 3 Sticker CTA', visual: 'Link/DM sticker cleanly above bottom fold', audio_or_copy: chosen.cta, on_screen_text: 'Reply / Tap Link' }
          ]
        : [
            { step: 'Single Frame 4:5', visual: `${profile.visual_identity || 'Balanced portrait layout'} · ${palette}`, audio_or_copy: chosen.caption, on_screen_text: cleanTopic.slice(0, 44) }
          ];
  return {
    id: rid('brief'),
    brand_id: brand.id,
    brand_name: brand.name,
    campaign_id: campaign_id || null,
    format_type,
    topic: cleanTopic,
    caption_style,
    language: lang,
    concept: `${format_type.toUpperCase()} execution for ${brand.name} tailored to ${profile.target_audience?.slice(0, 60) || 'target readers'}.`,
    hook: chosen.hook,
    visual_direction: `${profile.visual_identity || 'Clean editorial framing'} · Palette: ${palette}`,
    scene_breakdown: scenes,
    on_screen_text: scenes.map(s => s.on_screen_text),
    caption: chosen.caption,
    hashtags: capRes.hashtags,
    cta: chosen.cta,
    cover_design_guidance: `Protect safe crop zones (${format_type === 'reel' ? '1:1 grid crop in 9:16' : '4:5 portrait frame'}) and maintain >= 4.5:1 text contrast over ${palette}.`,
    brand_consistency_notes: `Isolated to ${brand.name} voice (${profile.brand_voice || 'grounded'}) · Restrictions respected.`,
    generation_source: 'brand_intelligence_engine_demo',
    human_approval_required: true
  };
}

function buildDemoQualityScore({ content, brand_id }) {
  const { brand, profile } = getBrandProfileFields(brand_id || content?.brand);
  const cap = String(content?.caption || '').trim();
  const full = `${cap} ${(content?.hashtags || []).join(' ')} ${content?.creative_brief?.concept || ''}`;
  const lower = full.toLowerCase();
  const restrictions = String(profile.content_restrictions || '').split(/[\n,;]+/).map(x => x.trim()).filter(x => x.length >= 3 && lower.includes(x.toLowerCase()));
  const suggestions = [];
  const brandScore = restrictions.length ? 35 : 88;
  if (restrictions.length) suggestions.push(`Remove restricted term(s): ${restrictions.join(', ')}`);
  const clarityScore = cap.length >= 35 ? 86 : 48;
  if (clarityScore < 70) suggestions.push('Provide a clearer, complete caption (>35 chars).');
  const briefOk = Boolean(content?.creative_brief?.visual_direction || content?.media_id || content?.media_asset_id || content?.preview_url);
  const visualScore = briefOk ? 85 : 52;
  if (!briefOk) suggestions.push('Attach a visual asset or generate a Creative Brief before approval.');
  const ctaScore = /save|reply|comment|dm|share|link|\?/i.test(full) ? 88 : 56;
  if (ctaScore < 70) suggestions.push('Add a specific CTA (Save, Reply, DM, or discussion question).');
  const dims = {
    brand_consistency: { score: brandScore, label: 'Brand Consistency' },
    audience_relevance: { score: cap ? 84 : 40, label: 'Audience Relevance' },
    clarity: { score: clarityScore, label: 'Clarity' },
    originality: { score: /game-changer|unlock your potential/i.test(lower) ? 50 : 88, label: 'Originality' },
    visual_quality: { score: visualScore, label: 'Visual Quality' },
    cta_quality: { score: ctaScore, label: 'CTA Quality' },
    platform_compatibility: { score: cap.length <= 2200 ? 92 : 45, label: 'Platform Compatibility' },
    factual_accuracy: { score: /100% guaranteed|scientifically proven/i.test(lower) ? 45 : 90, label: 'Factual Accuracy' }
  };
  const overall = Math.round(Object.values(dims).reduce((n, d) => n + d.score, 0) / 8);
  const readiness = restrictions.length ? 'blocked' : (overall >= 78 ? 'strong' : 'needs_refinement');
  return {
    content_id: content?.id || null,
    version_number: content?.current_version || 1,
    brand_id: brand.id,
    overall_score: overall,
    readiness_level: readiness,
    dimensions: dims,
    suggestions,
    restrictions_triggered: restrictions,
    human_approval_required: true,
    auto_approved: false
  };
}

function renderQualityScorecardHtml(score) {
  if (!score || !score.dimensions) return '';
  const badgeCls = score.readiness_level === 'strong' ? 'good' : (score.readiness_level === 'blocked' ? 'danger' : 'warn');
  const badgeIcon = score.readiness_level === 'strong' ? '✓' : (score.readiness_level === 'blocked' ? '⛔' : '⚠');
  return `
    <div class="panel panel-pad" style="margin-top:12px; background:var(--bg-surface-elevated);">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:12px;">
        <div>
          <div class="eyebrow">PRE-APPROVAL QUALITY SCORECARD</div>
          <strong style="font-size:18px;">Overall Score: ${e(score.overall_score)} / 100</strong>
        </div>
        <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
          <span class="tag ${badgeCls}">${badgeIcon} ${e(String(score.readiness_level || '').replaceAll('_', ' ').toUpperCase())}</span>
          <span class="tag">Human Review Required</span>
        </div>
      </div>
      <div class="intel-score-grid">
        ${Object.entries(score.dimensions).map(([k, d]) => {
          const fill = d.score >= 80 ? '#18C99A' : (d.score >= 60 ? '#F4B942' : '#F15B66');
          return `
            <div class="intel-score-card">
              <div style="display:flex; justify-content:space-between; font-size:12px; font-weight:700;">
                <span>${e(d.label || k)}</span>
                <span>${e(d.score)}</span>
              </div>
              <div class="intel-score-bar"><div class="intel-score-fill" style="width:${Math.min(100, Math.max(4, Number(d.score) || 0))}%; background:${fill};"></div></div>
            </div>
          `;
        }).join('')}
      </div>
      ${score.restrictions_triggered?.length ? `
        <div class="notice error" style="margin-top:10px;">⛔ <b>Restricted Terms Detected:</b> ${e(score.restrictions_triggered.join(', '))}</div>
      ` : ''}
      ${score.suggestions?.length ? `
        <div style="margin-top:10px;">
          <div style="font-size:12px; font-weight:700; margin-bottom:4px;">Improvement Suggestions:</div>
          <ul style="margin:0 0 0 18px; font-size:12.5px; color:var(--text-muted);">
            ${score.suggestions.map(s => `<li>${e(s)}</li>`).join('')}
          </ul>
        </div>
      ` : ''}
    </div>
  `;
}

function accountName(id) {
  return state.accounts.find(a => a.id === id)?.label || id || 'Account';
}

function campaignName(id) {
  return state.campaigns.find(c => c.id === id)?.name || id || 'No campaign';
}

function tag(status) {
  const value = String(status || 'unknown');
  const good = ['active', 'published', 'approved', 'imported', 'ready', 'completed', 'success', 'delivered'].includes(value);
  const danger = ['dead', 'failed', 'uncertain', 'suspended'].includes(value);
  const warn = ['draft', 'pending', 'queued', 'waiting_import', 'paused', 'held', 'retry', 'scheduled'].includes(value);
  return `<span class="tag ${danger ? 'danger' : good ? 'good' : warn ? 'warn' : ''}">${e(value.replaceAll('_', ' '))}</span>`;
}

function isDemo() {
  return env.mode === 'demo';
}

function countBy(list, field, key) {
  return list.filter(x => x[field] === key).length;
}

function sumNumbers(list) {
  return list.reduce((a, v) => a + (Number(v) || 0), 0);
}

function setTheme(theme) {
  state.theme = theme;
  if (typeof document !== 'undefined' && document.documentElement?.setAttribute) {
    document.documentElement.setAttribute('data-theme', theme);
  }
  try {
    localStorage.setItem('yuj_theme', theme);
  } catch {}
}

function toggleTheme() {
  const current = (typeof document !== 'undefined' && document.documentElement?.getAttribute?.('data-theme')) || state.theme || 'dark';
  setTheme(current === 'dark' ? 'light' : 'dark');
}

/**
 * Synchronizes the Framer Motion animated sliding pill (layoutId="activeSidebarPill")
 * with the currently active sidebar navigation item using spring physics.
 */
function syncActiveSidebarPill(immediate = false) {
  if (typeof document === 'undefined') return;
  const pill = typeof document.getElementById === 'function' ? document.getElementById('activeSidebarPill') : null;
  if (!pill || !pill.style) return;
  const container = typeof document.getElementById === 'function' ? document.getElementById('sidebarNavContainer') : null;
  if (!container || typeof container.getBoundingClientRect !== 'function') return;

  const activeItem = typeof container.querySelector === 'function' ? container.querySelector('.nav-item.active') : null;
  if (!activeItem || typeof activeItem.getBoundingClientRect !== 'function') {
    if (pill.style) pill.style.opacity = '0';
    return;
  }

  const containerRect = container.getBoundingClientRect();
  const itemRect = activeItem.getBoundingClientRect();
  if (!itemRect || !containerRect || itemRect.width === 0 || itemRect.height === 0) {
    if (pill.style) pill.style.opacity = '0';
    return;
  }

  const top = itemRect.top - containerRect.top + (container.scrollTop || 0);
  const left = itemRect.left - containerRect.left;
  const width = itemRect.width;
  const height = itemRect.height;

  if (immediate) {
    pill.style.transition = 'none';
  } else {
    pill.style.transition = '';
  }

  pill.style.transform = `translate3d(${Math.round(left)}px, ${Math.round(top)}px, 0)`;
  pill.style.width = `${Math.round(width)}px`;
  pill.style.height = `${Math.round(height)}px`;
  pill.style.opacity = '1';

  if (immediate && typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(() => {
      if (pill && pill.style) pill.style.transition = '';
    });
  }
}

// --------------------------------------------------------------------------
// 7. CORE UI RENDER ENGINE
// --------------------------------------------------------------------------
function render() {
  const pages = {
    overview: renderOverview,
    campaigns: renderCampaigns,
    planner: renderPlanner,
    creative: renderCreative,
    reviews: renderReviews,
    calendar: renderCalendar,
    analytics: renderAnalytics,
    intelligence: renderIntelligence,
    ecosystem: renderEcosystem,
    operations: renderOperations,
    settings: renderSettings
  };
  
  const names = {
    overview: 'Command Center',
    campaigns: 'Campaigns',
    planner: 'Content Planner',
    creative: 'Creative Lab',
    reviews: 'Review Queue',
    calendar: 'Publishing Calendar',
    analytics: 'Performance',
    intelligence: 'AI Intelligence',
    ecosystem: 'Ecosystem & Events',
    operations: 'Pipeline Health',
    settings: 'Connections & Settings'
  };

  if (!pages[state.page]) state.page = 'overview';

  const breadcrumb = $('breadcrumbCurrent');
  if (breadcrumb) breadcrumb.textContent = names[state.page] || 'Command Center';

  const revCount = $('sidebarReviewCount');
  if (revCount) revCount.textContent = state.content.filter(c => c.status === 'draft').length;

  const sideMode = $('sidebarMode');
  if (sideMode) sideMode.textContent = isDemo() ? 'Preview Workspace' : 'Connected Studio';

  const banner = $('modeBanner');
  if (banner) {
    banner.classList.toggle('live-mode', !isDemo());
    const bannerText = $('modeBannerText');
    if (bannerText) {
      bannerText.innerHTML = isDemo()
        ? '<b>Preview Mode:</b> Offline seeded demonstration data and simulated local workflows. No real accounts or Meta channels will be published.'
        : '<b>Connected Mode:</b> Live Social Studio data. Publication strictly requires explicit human approval and scheduling.';
    }
  }

  const dot = $('notificationDot');
  if (dot) dot.style.display = state.alertCount ? 'block' : 'none';

  document.querySelectorAll('.nav-item').forEach(x => {
    const active = x.dataset.page === state.page;
    x.classList.toggle('active', active);
    if (active) x.setAttribute('aria-current', 'page');
    else x.removeAttribute('aria-current');
  });
  syncActiveSidebarPill();

  const appView = $('appView');
  if (appView) {
    const intro = ccMotion.lastPage !== state.page;
    ccMotion.lastPage = state.page;
    appView.innerHTML = (pages[state.page] || renderOverview)();
    hydrateIcons(appView);
    if (appView.classList) {
      appView.classList.remove('cc-intro');
      if (intro && !ccReducedMotion()) {
        void appView.offsetWidth;
        appView.classList.add('cc-intro');
      }
    }
    ccEnhance(appView);
  }

  if (typeof document !== 'undefined') {
    document.title = `${names[state.page]} · YUJ Studio`;
  }
}

function renderError(msg) {
  const appView = $('appView');
  if (!appView) return;
  appView.innerHTML = `
    <div class="empty-state">
      <div class="empty-icon">${icon('alert')}</div>
      <h3>Unable to connect to gateway services</h3>
      <p>${e(msg)}</p>
      <button class="btn btn-subtle" data-action="refresh">${icon('refresh')} Retry Gateway Connection</button>
    </div>
  `;
  hydrateIcons(appView);
}

function pageHead(label, title, subtitle, actions = '', raw = false) {
  return `
    <div class="page-heading">
      <div>
        <div class="eyebrow">${raw ? label : e(label)}</div>
        <h1>${raw ? title : e(title)}</h1>
        <p>${raw ? subtitle : e(subtitle)}</p>
      </div>
      <div class="heading-actions">${actions}</div>
    </div>
  `;
}

function empty(title, subtitle, action = '') {
  return `
    <div class="empty-state">
      <div class="empty-icon">${icon('image')}</div>
      <h3>${e(title)}</h3>
      <p>${e(subtitle)}</p>
      ${action}
    </div>
  `;
}

// --------------------------------------------------------------------------
// 8. SCREEN 1: COMMAND CENTER (FLAGSHIP DASHBOARD)
// --------------------------------------------------------------------------

// --------------------------------------------------------------------------
// DYNAMIC SVG SPLINE & ANALYTICAL AGGREGATION
// --------------------------------------------------------------------------
function makeSvgPath(pts) {
  if (!pts || pts.length === 0) return '';
  if (pts.length === 1) return `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
  let path = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i === 0 ? i : i - 1];
    const p1 = pts[i];
    const p2 = pts[i + 1];
    const p3 = pts[i + 2 < pts.length ? i + 2 : i + 1];

    const cp1x = p1[0] + (p2[0] - p0[0]) / 6;
    const cp1y = p1[1] + (p2[1] - p0[1]) / 6;
    const cp2x = p2[0] - (p3[0] - p1[0]) / 6;
    const cp2y = p2[1] - (p3[1] - p1[1]) / 6;

    path += ` C ${cp1x.toFixed(1)} ${cp1y.toFixed(1)}, ${cp2x.toFixed(1)} ${cp2y.toFixed(1)}, ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
  }
  return path;
}

function getAggregatedAnalytics() {
  const isDemoMode = isDemo();
  const days = Number(state.perfPeriod || state.analyticsPeriodDays || 30);
  const platformFilter = (state.perfPlatform || 'all').toLowerCase();
  const campaignFilter = state.perfCampaign || '';

  const insight = state.insights || {};
  let rawGroups = Array.isArray(insight.groups) ? insight.groups : [];
  let rawTimeSeries = Array.isArray(insight.time_series) ? insight.time_series : [];
  let rawPosts = Array.isArray(insight.posts) ? insight.posts : [];

  if (!isDemoMode && rawTimeSeries.length === 0 && Array.isArray(state.jobs)) {
    const nowMs = Date.now();
    const cutoffMs = nowMs - days * 24 * 60 * 60 * 1000;
    const dailyMap = new Map();

    state.jobs.forEach(j => {
      if (j.status === 'published' && j.published_at) {
        const postTime = new Date(j.published_at).getTime();
        if (postTime >= cutoffMs) {
          const dateStr = new Date(j.published_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
          if (!dailyMap.has(dateStr)) {
            dailyMap.set(dateStr, { date: dateStr, reach: 0, views: 0, engagements: 0, count: 0 });
          }
          const item = dailyMap.get(dateStr);
          item.count++;
          if (j.metrics) {
            item.reach += Number(j.metrics.reach) || 0;
            item.views += Number(j.metrics.views) || 0;
            item.engagements += (Number(j.metrics.likes) || 0) + (Number(j.metrics.comments) || 0) + (Number(j.metrics.shares) || 0) + (Number(j.metrics.saved) || 0);
          }
        }
      }
    });
    rawTimeSeries = Array.from(dailyMap.values());
  }

  let filteredGroups = rawGroups;
  if (platformFilter !== 'all') {
    filteredGroups = filteredGroups.filter(g => (g.platform || '').toLowerCase() === platformFilter);
  }
  if (campaignFilter) {
    const targetCampaign = state.campaigns.find(c => c.id === campaignFilter);
    if (targetCampaign && Array.isArray(targetCampaign.brands)) {
      filteredGroups = filteredGroups.filter(g => targetCampaign.brands.includes(g.brand));
    }
  }

  let totalViews = 0;
  let totalReach = 0;
  let totalLikes = 0;
  let totalComments = 0;
  let totalSaved = 0;
  let totalShares = 0;
  let hasObservedViews = false;
  let hasObservedReach = false;

  filteredGroups.forEach(g => {
    const m = g.metrics || {};
    if (m.views?.total_observed != null) {
      totalViews += m.views.total_observed;
      hasObservedViews = true;
    }
    if (m.reach?.total_observed != null) {
      totalReach += m.reach.total_observed;
      hasObservedReach = true;
    }
    if (m.likes?.total_observed != null) totalLikes += m.likes.total_observed;
    if (m.comments?.total_observed != null) totalComments += m.comments.total_observed;
    if (m.saved?.total_observed != null) totalSaved += m.saved.total_observed;
    if (m.shares?.total_observed != null) totalShares += m.shares.total_observed;
  });

  if (filteredGroups.length === 0) {
    rawPosts.forEach(p => {
      if (p.views != null) { totalViews += Number(p.views); hasObservedViews = true; }
      if (p.reach != null) { totalReach += Number(p.reach); hasObservedReach = true; }
      if (p.likes != null) totalLikes += Number(p.likes);
      if (p.comments != null) totalComments += Number(p.comments);
      if (p.saved != null) totalSaved += Number(p.saved);
      if (p.shares != null) totalShares += Number(p.shares);
    });
    if (!hasObservedViews || !hasObservedReach) {
      rawTimeSeries.forEach(t => {
        if (!hasObservedViews && t.views != null) { totalViews += Number(t.views); hasObservedViews = true; }
        if (!hasObservedReach && t.reach != null) { totalReach += Number(t.reach); hasObservedReach = true; }
      });
    }
  }

  const totalEngagements = totalLikes + totalComments + totalSaved + totalShares;
  const engagementRate = (hasObservedViews && totalViews > 0)
    ? ((totalEngagements / totalViews) * 100).toFixed(2) + '%'
    : (hasObservedViews ? '0.00%' : '—');

  let timeSeries = rawTimeSeries;
  if (days <= 7) {
    timeSeries = timeSeries.slice(-4);
  } else if (days <= 30) {
    timeSeries = timeSeries.slice(-8);
  }

  let filteredPosts = rawPosts;
  if (platformFilter !== 'all') {
    filteredPosts = filteredPosts.filter(p => (p.platform || '').toLowerCase() === platformFilter);
  }
  if (campaignFilter) {
    const targetCampaign = state.campaigns.find(c => c.id === campaignFilter);
    if (targetCampaign) {
      filteredPosts = filteredPosts.filter(p => p.campaign_id === campaignFilter || (targetCampaign.brands || []).includes(p.brand));
    }
  }

  const allCaptions = (state.content || []).map(c => c.caption || '').join(' ');
  const hashtagMatches = allCaptions.match(/#[a-zA-Z0-9_]+/g) || [];
  const hashtagCounts = new Map();
  hashtagMatches.forEach(tag => {
    hashtagCounts.set(tag, (hashtagCounts.get(tag) || 0) + 1);
  });
  const topHashtags = Array.from(hashtagCounts.entries())
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([tag, count]) => ({ tag, count }));

  const platformMap = new Map();
  filteredGroups.forEach(g => {
    const p = (g.platform || 'other').toLowerCase();
    const reach = Number(g.metrics?.reach?.total_observed) || 0;
    const posts = Number(g.published_posts) || 0;
    const prev = platformMap.get(p) || { reach: 0, posts: 0 };
    platformMap.set(p, { reach: prev.reach + reach, posts: prev.posts + posts });
  });

  const platformBreakdown = Array.from(platformMap.entries()).map(([platform, data]) => {
    const pct = (hasObservedReach && totalReach > 0) ? ((data.reach / totalReach) * 100).toFixed(1) : '0';
    return { platform, reach: data.reach, posts: data.posts, percentage: pct };
  });

  const brandMap = new Map();
  (state.content || []).forEach(c => {
    const b = c.brand || 'other';
    brandMap.set(b, (brandMap.get(b) || 0) + 1);
  });
  const totalContentCount = state.content?.length || 1;
  const brandBreakdown = Array.from(brandMap.entries()).map(([brand, count]) => ({
    brand,
    count,
    percentage: ((count / totalContentCount) * 100).toFixed(1)
  })).sort((a, b) => b.count - a.count);

  return {
    days,
    platformFilter,
    campaignFilter,
    totalViews: hasObservedViews ? totalViews : null,
    totalReach: hasObservedReach ? totalReach : null,
    totalEngagements,
    engagementRate,
    totalLikes,
    totalComments,
    totalSaved,
    totalShares,
    groups: filteredGroups,
    timeSeries,
    posts: filteredPosts,
    topHashtags,
    platformBreakdown,
    brandBreakdown
  };
}

function renderPulseChart() {
  const analytics = getAggregatedAnalytics();
  const pts = ccPulseSeriesData(analytics.timeSeries || []);
  if (!state.pulseSeries) state.pulseSeries = { reach: true, views: true, eng: false };

  if (state.pulseLoading) {
    return `<div class="cc-plot" aria-busy="true" aria-label="Loading telemetry"><div class="cc-skel" style="height:220px;border-radius:12px"></div></div>`;
  }

  if (state.pulseError) {
    return `
      <div class="cc-empty-chart" role="alert">
        <div class="cc-empty-copy">
          <strong style="color:#F7C25C">Telemetry could not be loaded</strong>
          <span>${e(state.pulseError)}</span>
          <div class="cc-empty-actions"><button class="btn btn-sm btn-subtle" data-action="refresh">${icon('refresh')} Retry</button></div>
        </div>
      </div>`;
  }

  if (pts.length === 0) {
    const noAcc = !state.accounts.length;
    const anyPublished = state.jobs.some(j => j.status === 'published');
    const copy = noAcc
      ? { t: 'Connect an account to start measuring', s: 'Reach and engagement appear here once a connected account has published posts.', a: `<button class="btn btn-sm btn-primary" data-action="navigate" data-target="settings">${icon('link')} Open connections</button>` }
      : anyPublished
        ? { t: 'Waiting for metrics from Meta', s: `Posts are published but no reach or views were reported for the last ${state.pulsePeriod || 30} days. Metrics usually arrive within a day of publishing.`, a: `<button class="btn btn-sm btn-subtle" data-action="refresh">${icon('refresh')} Check again</button>` }
        : { t: 'No published posts in this window yet', s: `Publish your first post and its reach and engagement will chart here. Window: last ${state.pulsePeriod || 30} days.`, a: `<button class="btn btn-sm btn-primary" data-action="navigate" data-target="planner">${icon('calendar')} Plan content</button> <button class="btn btn-sm btn-subtle" data-action="navigate" data-target="calendar">Open calendar</button>` };
    return `
      <div class="cc-empty-chart">
        <svg viewBox="0 0 1000 300" preserveAspectRatio="none" aria-hidden="true">
          ${[20, 97, 173].map(y => `<line x1="60" y1="${y}" x2="970" y2="${y}" stroke="#263449" stroke-dasharray="3,5"/>`).join('')}
          <line x1="60" y1="250" x2="970" y2="250" stroke="#263449"/>
        </svg>
        <div class="cc-empty-copy"><strong>${e(copy.t)}</strong><span>${e(copy.s)}</span><div class="cc-empty-actions">${copy.a}</div></div>
      </div>`;
  }

  const vis = state.pulseSeries;
  const active = CC_SERIES.filter(s => vis[s.key] && pts.some(p => p[s.key] != null));
  if (!active.length) {
    return `<div class="cc-empty-chart"><div class="cc-empty-copy"><strong>Select a series</strong><span>Turn on Reach, Views or Engagement above to draw the chart.</span></div></div>`;
  }

  const peak = Math.max(...active.flatMap(s => pts.map(p => Number(p[s.key]) || 0)), 10);
  const factor = Math.pow(10, Math.floor(Math.log10(peak)));
  const maxVal = Math.ceil((peak * 1.15) / factor) * factor;
  const fmt = v => v >= 1000 ? (v / 1000).toFixed(v % 1000 === 0 ? 0 : 1) + 'k' : String(Math.round(v));
  const yTicks = [1, 0.66, 0.33, 0].map((f, i) => ({ label: fmt(Math.round(maxVal * f)), y: Math.round(20 + i * 76.67) }));

  const plotLeft = 60, plotRight = 970, baseY = 250, topY = 20;
  const plotWidth = plotRight - plotLeft, plotHeight = baseY - topY;
  const coords = pts.map((p, i) => {
    const x = pts.length === 1 ? (plotLeft + plotRight) / 2 : plotLeft + (i / (pts.length - 1)) * plotWidth;
    const ys = {};
    CC_SERIES.forEach(s => { ys[s.key] = p[s.key] != null ? baseY - (Number(p[s.key]) / maxVal) * plotHeight : null; });
    return { ...p, x, ys, index: i };
  });
  const pathFor = key => {
    const list = coords.filter(c => c.ys[key] != null);
    if (!list.length) return { line: '', area: '' };
    if (list.length === 1) { const c = list[0]; return { line: `M ${c.x - 20} ${c.ys[key]} L ${c.x + 20} ${c.ys[key]}`, area: '' }; }
    const line = makeSvgPath(list.map(c => [c.x, c.ys[key]]));
    return { line, area: `${line} L ${list[list.length - 1].x} ${baseY} L ${list[0].x} ${baseY} Z` };
  };

  const activeIdx = (state.pulseHoverIndex != null && state.pulseHoverIndex >= 0 && state.pulseHoverIndex < coords.length)
    ? state.pulseHoverIndex : Math.max(0, coords.length - 1);
  const ap = coords[activeIdx];
  const topPoint = Math.min(...active.map(s => ap.ys[s.key]).filter(v => v != null));
  const dataAttrs = c => `data-index="${c.index}" data-date="${e(c.date)}" data-reach="${c.reach ?? ''}" data-views="${c.views ?? ''}" data-eng="${c.eng ?? ''}" data-x="${c.x}" data-y="${Math.min(...active.map(s => c.ys[s.key]).filter(v => v != null))}"`;
  const label = c => `${c.date}: ${active.map(s => `${s.label.toLowerCase()} ${formatNumber(Number(c[s.key]))}`).join(', ')}`;

  return `
    <div class="cc-plot">
      <div class="pulse-tooltip-box" id="pulseTooltipBox" style="left:${Math.max(9, Math.min(91, ap.x / 10))}%; top:${Math.max(4, topPoint / 3)}%;">
        <div class="pulse-tooltip-date cc-mono" id="pulseTooltipDate">${e(ap.date)}</div>
        <div id="pulseTooltipRows">${ccPulseTipRows({ reach: ap.reach ?? '', views: ap.views ?? '', eng: ap.eng ?? '' })}</div>
      </div>
      <svg viewBox="0 0 1000 300" role="group" aria-label="Marketing performance over time. Use Tab to move between data points.">
        <defs>${active.map(s => `<linearGradient id="ccGrad-${s.key}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" style="stop-color:${s.color}" stop-opacity="0.22"/><stop offset="100%" style="stop-color:${s.color}" stop-opacity="0"/></linearGradient>`).join('')}</defs>
        ${yTicks.map(t => `
          <line x1="${plotLeft}" y1="${t.y}" x2="${plotRight}" y2="${t.y}" stroke="#263449" stroke-dasharray="${t.y === baseY ? 'none' : '3,5'}"/>
          <text x="${plotLeft - 14}" y="${t.y + 4}" fill="#7C8CA3" font-size="11" text-anchor="end" font-family="JetBrains Mono, monospace">${e(t.label)}</text>`).join('')}
        ${coords.map(c => `<text x="${c.x}" y="278" fill="#7C8CA3" font-size="11" text-anchor="middle" font-family="JetBrains Mono, monospace">${e(c.date)}</text>`).join('')}
        ${active.map(s => { const p = pathFor(s.key); return `${p.area ? `<path d="${p.area}" fill="url(#ccGrad-${s.key})"/>` : ''}<path class="cc-line ${s.cls}" d="${p.line}"/>`; }).join('')}
        ${coords.map(c => `
          <g class="pulse-point-group ${c.index === activeIdx ? 'is-active' : ''}" data-action="pulse-hover-point" ${dataAttrs(c)} tabindex="0" role="button" aria-label="${e(label(c))}" style="cursor:pointer;">
            ${active.map(s => c.ys[s.key] != null ? `<circle class="${s.cls}" cx="${c.x}" cy="${c.ys[s.key]}"/>` : '').join('')}
            <rect x="${c.x - 24}" y="10" width="48" height="250" fill="transparent"/>
          </g>`).join('')}
      </svg>
    </div>`;
}

function renderPerformanceTrendChart(analytics) {
  const pts = analytics.timeSeries || [];

  if (state.perfLoading) {
    return `
      <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:160px; gap:10px; color:#818D9D;">
        <div style="width:24px; height:24px; border:2.5px solid #202834; border-top-color:#FF793D; border-radius:50%; animation:spin 0.8s linear infinite;"></div>
        <span style="font-size:12px;">Updating performance telemetry...</span>
      </div>
    `;
  }

  if (pts.length === 0) {
    return `
      <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:160px; gap:6px; color:#6C7A8D; text-align:center; padding:16px;">
        <span style="font-size:13px; font-weight:600; color:#F3F5F7;">No Daily Insights Recorded</span>
        <span style="font-size:12px;">Publish and measure posts to view daily engagement trends.</span>
      </div>
    `;
  }

  const maxEng = Math.max(...pts.map(p => Number(p.engagements || (p.likes + p.comments + p.saved + p.shares)) || 0), 0);
  const maxViews = Math.max(...pts.map(p => Number(p.views) || 0), 0);
  const peak = Math.max(maxEng, maxViews, 100);
  const factor = Math.pow(10, Math.floor(Math.log10(peak)));
  const maxVal = Math.ceil((peak * 1.15) / factor) * factor;

  const yTicks = [
    { val: maxVal, label: maxVal >= 1000 ? (maxVal / 1000).toFixed(maxVal % 1000 === 0 ? 0 : 1) + 'k' : String(maxVal), y: 20 },
    { val: Math.round(maxVal * 0.66), label: Math.round(maxVal * 0.66) >= 1000 ? (Math.round(maxVal * 0.66) / 1000).toFixed(1) + 'k' : String(Math.round(maxVal * 0.66)), y: 55 },
    { val: Math.round(maxVal * 0.33), label: Math.round(maxVal * 0.33) >= 1000 ? (Math.round(maxVal * 0.33) / 1000).toFixed(1) + 'k' : String(Math.round(maxVal * 0.33)), y: 95 },
    { val: 0, label: '0', y: 135 }
  ];

  const plotLeft = 40;
  const plotRight = 515;
  const plotWidth = plotRight - plotLeft;
  const baseY = 135;
  const topY = 20;
  const plotHeight = baseY - topY;

  const coords = pts.map((p, i) => {
    const x = pts.length === 1 ? (plotLeft + plotRight) / 2 : plotLeft + (i / (pts.length - 1)) * plotWidth;
    const engVal = Number(p.engagements || (p.likes + p.comments + p.saved + p.shares)) || 0;
    const yEng = baseY - (engVal / maxVal) * plotHeight;
    const yViews = baseY - ((Number(p.views) || 0) / maxVal) * plotHeight;
    return { ...p, engVal, x, yEng, yViews, index: i };
  });

  const engLine = coords.length === 1 ? `M ${coords[0].x - 15} ${coords[0].yEng} L ${coords[0].x + 15} ${coords[0].yEng}` : makeSvgPath(coords.map(c => [c.x, c.yEng]));
  const viewsLine = coords.length === 1 ? `M ${coords[0].x - 15} ${coords[0].yViews} L ${coords[0].x + 15} ${coords[0].yViews}` : makeSvgPath(coords.map(c => [c.x, c.yViews]));

  const engArea = coords.length === 1
    ? `M ${coords[0].x - 15} ${coords[0].yEng} L ${coords[0].x + 15} ${coords[0].yEng} L ${coords[0].x + 15} ${baseY} L ${coords[0].x - 15} ${baseY} Z`
    : `${engLine} L ${coords[coords.length - 1].x} ${baseY} L ${coords[0].x} ${baseY} Z`;
  const viewsArea = coords.length === 1
    ? `M ${coords[0].x - 15} ${coords[0].yViews} L ${coords[0].x + 15} ${coords[0].yViews} L ${coords[0].x + 15} ${baseY} L ${coords[0].x - 15} ${baseY} Z`
    : `${viewsLine} L ${coords[coords.length - 1].x} ${baseY} L ${coords[0].x} ${baseY} Z`;

  const activeIdx = (state.perfHoverIndex != null && state.perfHoverIndex >= 0 && state.perfHoverIndex < coords.length)
    ? state.perfHoverIndex
    : Math.max(0, coords.length - 2);
  const activePt = coords[activeIdx] || coords[0];
  const tooltipLeftPct = Math.max(14, Math.min(86, (activePt.x / 540) * 100));

  return `
    <div style="position:relative; width:100%; height:160px;">
      <div id="perfTrendTooltip" style="position:absolute; left:${tooltipLeftPct}%; top:${Math.max(6, Math.min(activePt.yEng, activePt.yViews) - 38)}px; transform:translateX(-50%); background:#151B26; border:1px solid #293444; border-radius:6px; padding:6px 10px; font-size:11px; box-shadow:0 6px 20px rgba(0,0,0,0.6); pointer-events:none; z-index:10; white-space:nowrap; transition:left 0.15s ease, top 0.15s ease;">
        <div style="color:#6C7A8D; font-weight:700; margin-bottom:2px;">${e(activePt.date)}</div>
        <div style="color:#FF793D; font-weight:700;">● Eng: ${formatNumber(activePt.engVal)}</div>
        <div style="color:#16B8E8; font-weight:700;">● Views: ${formatNumber(activePt.views)}</div>
      </div>

      <svg viewBox="0 0 540 160" preserveAspectRatio="none" style="width:100%; height:100%; overflow:visible;">
        <defs>
          <linearGradient id="trendGradOrange" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#FF793D" stop-opacity="0.30" />
            <stop offset="100%" stop-color="#FF793D" stop-opacity="0.0" />
          </linearGradient>
          <linearGradient id="trendGradCyan" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#16B8E8" stop-opacity="0.25" />
            <stop offset="100%" stop-color="#16B8E8" stop-opacity="0.0" />
          </linearGradient>
        </defs>

        ${yTicks.map(t => `
          <line x1="${plotLeft}" y1="${t.y}" x2="${plotRight}" y2="${t.y}" stroke="#202834" stroke-dasharray="${t.y === baseY ? 'none' : '2,2'}" />
          <text x="${plotLeft - 8}" y="${t.y + 4}" fill="#6C7A8D" font-size="10" text-anchor="end">${e(t.label)}</text>
        `).join('')}

        ${coords.map(c => `
          <text x="${c.x}" y="152" fill="#6C7A8D" font-size="10" text-anchor="middle">${e(c.date)}</text>
        `).join('')}

        <path d="${engArea}" fill="url(#trendGradOrange)" />
        <path d="${viewsArea}" fill="url(#trendGradCyan)" />

        <path d="${engLine}" fill="none" stroke="#FF793D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
        <path d="${viewsLine}" fill="none" stroke="#16B8E8" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />

        ${coords.map((c, i) => `
          <g class="perf-point-group" data-action="perf-hover-point" data-index="${i}" data-date="${e(c.date)}" data-eng="${c.engVal}" data-views="${c.views}" data-x="${c.x}" data-y="${Math.min(c.yEng, c.yViews)}" style="cursor:pointer;">
            <circle cx="${c.x}" cy="${c.yEng}" r="${i === activeIdx ? '5' : '3.5'}" fill="${i === activeIdx ? '#FF793D' : '#0D1119'}" stroke="#FF793D" stroke-width="${i === activeIdx ? '2.5' : '2'}" />
            <circle cx="${c.x}" cy="${c.yViews}" r="${i === activeIdx ? '5' : '3.5'}" fill="${i === activeIdx ? '#16B8E8' : '#0D1119'}" stroke="#16B8E8" stroke-width="${i === activeIdx ? '2.5' : '2'}" />
            <rect x="${c.x - 16}" y="10" width="32" height="130" fill="transparent" />
          </g>
        `).join('')}
      </svg>
    </div>
  `;
}

// --------------------------------------------------------------------------
// COMMAND CENTER KIT — small, pure presentational helpers for the dashboard.
// Every figure is derived from `state` (real data). Nothing here invents values.
// --------------------------------------------------------------------------
const ccMotion = { lastPage: null, kpi: new Map(), io: null };
const CC_PLATFORM_LABEL = { instagram: 'Instagram', facebook: 'Facebook', linkedin: 'LinkedIn', youtube: 'YouTube', tiktok: 'TikTok', twitter: 'X' };
const CC_DAY = 86400000;

function ccReducedMotion() {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

const ccTs = v => { const t = v ? new Date(v).getTime() : NaN; return Number.isFinite(t) ? t : null; };

/** Last-7-day flow of a list by timestamp. Returns null when no item carries a usable timestamp. */
function ccFlow(list, getTs) {
  const now = Date.now();
  const stamps = (list || []).map(getTs).map(ccTs).filter(t => t !== null);
  if (!stamps.length) return null;
  const buckets = Array(7).fill(0);
  let cur = 0, prev = 0;
  stamps.forEach(t => {
    const age = now - t;
    if (age >= 0 && age < 7 * CC_DAY) { cur++; buckets[6 - Math.floor(age / CC_DAY)]++; }
    else if (age >= 7 * CC_DAY && age < 14 * CC_DAY) prev++;
  });
  return { cur, prev, buckets };
}

/** Next-7-day load of scheduled items (forward-looking). */
function ccAhead(list, getTs) {
  const start = new Date(); start.setHours(0, 0, 0, 0);
  const buckets = Array(7).fill(0);
  let total = 0;
  (list || []).forEach(item => {
    const t = ccTs(getTs(item));
    if (t === null) return;
    const idx = Math.floor((t - start.getTime()) / CC_DAY);
    if (idx >= 0 && idx < 7) { buckets[idx]++; total++; }
  });
  return { total, buckets };
}

function ccSpark(buckets, color) {
  if (!buckets || !buckets.some(v => v > 0)) {
    return `<svg class="cmd-kpi-spark" viewBox="0 0 48 18" fill="none" aria-hidden="true"><path d="M2 9 H46" stroke="${color}" stroke-opacity=".5" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="3 3"/></svg>`;
  }
  const max = Math.max(...buckets, 1);
  const pts = buckets.map((v, i) => [2 + (i / (buckets.length - 1)) * 44, 16 - (v / max) * 13]);
  return `<svg class="cmd-kpi-spark" viewBox="0 0 48 18" fill="none" aria-hidden="true"><path d="${makeSvgPath(pts)}" stroke="${color}" stroke-width="1.8" stroke-linecap="round"/></svg>`;
}

function ccRing(num, den, color, ic) {
  const pct = den > 0 ? Math.max(0, Math.min(1, num / den)) : 0;
  const r = 24, circ = +(2 * Math.PI * r).toFixed(2), off = +(circ * (1 - pct)).toFixed(2);
  return `
    <div class="cmd-kpi-ring-wrap" data-ring-pct="${Math.round(pct * 100)}">
      <svg class="cmd-kpi-ring-svg" viewBox="0 0 58 58" aria-hidden="true">
        <circle class="track" cx="29" cy="29" r="${r}" fill="none" stroke-width="4.5" />
        <circle class="cmd-kpi-ring-fg" cx="29" cy="29" r="${r}" fill="none" stroke="${color}" stroke-width="4.5"
          stroke-linecap="round" style="--circ:${circ};--off:${off}" />
      </svg>
      <div class="cmd-kpi-icon" style="color:${color};">${icon(ic)}</div>
    </div>`;
}

function ccTrend(flow, noun) {
  if (!flow) return `<span class="cc-trend">No history yet</span>`;
  const dir = flow.cur > flow.prev ? 'up' : flow.cur < flow.prev ? 'down' : 'flat';
  const arrow = dir === 'up' ? '<path d="M12 19V5M5 12l7-7 7 7"/>' : dir === 'down' ? '<path d="M12 5v14M19 12l-7 7-7-7"/>' : '<path d="M5 12h14"/>';
  const title = `${flow.cur} ${noun} in the last 7 days, ${flow.prev} in the 7 days before`;
  return `<span class="cc-trend ${dir}" title="${e(title)}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${arrow}</svg>${flow.cur} ${e(noun)} · 7d</span>`;
}

function ccKpiCard({ key, page, title, value, color, ring, ic, flowHtml, spark, label }) {
  return `
    <div class="cmd-kpi-card" style="--kpi:${color};" data-action="navigate" data-target="${page}" role="button" tabindex="0" aria-label="${e(label)}">
      ${ring}
      <div class="cmd-kpi-body">
        <div class="cmd-kpi-title">${e(title)}</div>
        <div class="cmd-kpi-num"><span data-count="${value}" data-count-key="${key}">${formatNumber(value)}</span></div>
        <div class="cmd-kpi-trend">${flowHtml}${spark}</div>
      </div>
    </div>`;
}

/** Orbital radar of connected platforms. Live nodes = platforms with at least one ready account. */
function ccRadar(accounts, caps, status) {
  const by = new Map();
  (accounts || []).forEach(a => {
    const p = String(a?.platform || '').toLowerCase();
    if (!p) return;
    const v = by.get(p) || { total: 0, ready: 0 };
    v.total++; if (a.ready) v.ready++;
    by.set(p, v);
  });
  const capKeys = Object.keys(caps || {}).map(k => k.toLowerCase());
  const platforms = [...new Set(['instagram', 'facebook', 'linkedin', ...by.keys(), ...capKeys])].filter(p => icons[p]);
  const totalAcc = (accounts || []).length;
  const readyAcc = (accounts || []).filter(a => a?.ready).length;
  const n = platforms.length;
  const phase = p => `-${((Date.now() / 1000) % p).toFixed(1)}s`;
  const radii = [104, 142];
  const groups = [[], []];
  const links = [];
  platforms.forEach((p, i) => {
    const ring = i % 2, ang = (-90 + (i * 360) / n + ring * 25) * Math.PI / 180;
    const x = +(180 + radii[ring] * Math.cos(ang)).toFixed(1), y = +(180 + radii[ring] * Math.sin(ang)).toFixed(1);
    const info = by.get(p) || { total: 0, ready: 0 };
    const live = info.ready > 0;
    links.push(`<line class="link ${live ? '' : 'is-idle'}" x1="180" y1="180" x2="${x}" y2="${y}"/>`);
    groups[ring].push(`
      <g transform="translate(${x} ${y})" class="${live ? 'is-live' : 'is-idle'}">
        <g class="${ring ? 'counter-b' : 'counter-a'}" style="animation-delay:${phase(ring ? 140 : 90)}">
          <title>${e(CC_PLATFORM_LABEL[p] || p)}: ${info.total ? `${info.ready} of ${info.total} account(s) ready` : 'no account connected'}</title>
          <circle class="node-bg" r="19"/>
          <g class="node-icon" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" transform="translate(-9 -9) scale(.75)">${icons[p]}</g>
          ${info.total ? `<circle class="node-badge" cx="14" cy="-14" r="8"/><text class="node-count" x="14" y="-11">${info.total}</text>` : ''}
        </g>
      </g>`);
  });
  const label = platforms.map(p => `${CC_PLATFORM_LABEL[p] || p}: ${(by.get(p)?.ready) || 0} of ${(by.get(p)?.total) || 0} accounts ready`).join('; ');
  const caption = totalAcc
    ? `${readyAcc} of ${totalAcc} account${totalAcc === 1 ? '' : 's'} ready · Manage connections`
    : 'No accounts connected · Connect an account';
  return `
    <div class="cc-radar">
      <svg viewBox="0 0 360 360" role="img" aria-label="Connected platforms radar. ${e(label)}">
        <defs>
          <radialGradient id="ccSweepGrad" cx="180" cy="180" r="150" gradientUnits="userSpaceOnUse">
            <stop offset="0" stop-color="#00E5C0" stop-opacity="0"/><stop offset="1" stop-color="#00E5C0" stop-opacity=".16"/>
          </radialGradient>
          <radialGradient id="ccCoreGrad"><stop offset="0" stop-color="#FF762E" stop-opacity=".55"/><stop offset="1" stop-color="#FF762E" stop-opacity="0"/></radialGradient>
        </defs>
        <circle class="ring solid" cx="180" cy="180" r="168"/>
        <circle class="ring" cx="180" cy="180" r="142"/>
        <circle class="ring" cx="180" cy="180" r="104"/>
        <circle class="ring solid" cx="180" cy="180" r="66"/>
        ${[0, 90, 180, 270].map(a => `<line class="tick" x1="180" y1="${180 - 172}" x2="180" y2="${180 - 164}" transform="rotate(${a} 180 180)"/>`).join('')}
        <g class="sweep" style="animation-delay:${phase(9)}">
          <path d="M180 180 L180 30 A150 150 0 0 1 257.1 50.7 Z" fill="url(#ccSweepGrad)"/>
          <line x1="180" y1="180" x2="180" y2="30" stroke="#00E5C0" stroke-opacity=".45" stroke-width="1.2"/>
        </g>
        <g>${links.join('')}</g>
        <g class="orbit-a" style="animation-delay:${phase(90)}">${groups[0].join('')}</g>
        <g class="orbit-b" style="animation-delay:${phase(140)}">${groups[1].join('')}</g>
        <circle cx="180" cy="180" r="52" fill="url(#ccCoreGrad)"/>
        <circle class="core-disc" cx="180" cy="180" r="30" stroke="#FF762E" stroke-width="1.5"/>
        <text class="core-label" x="180" y="190">Y</text>
      </svg>
      <button type="button" class="cc-radar-caption" data-action="navigate" data-target="settings">${e(caption)}</button>
    </div>`;
}

function ccSystemStatus(failedCount) {
  if (isDemo()) return { cls: 'is-demo', text: 'Preview workspace' };
  if (failedCount > 0) return { cls: 'is-warn', text: `${failedCount} item${failedCount === 1 ? '' : 's'} need attention` };
  return { cls: '', text: 'YUJ Intelligence online' };
}

function ccStatusChip(failedCount) {
  const s = ccSystemStatus(failedCount);
  return `<span class="cc-status-chip ${s.cls}" role="status"><i aria-hidden="true"></i>${e(s.text)}</span>`;
}

function ccHourLabel(h) { const x = ((h % 24) + 24) % 24; return `${x % 12 === 0 ? 12 : x % 12} ${x < 12 ? 'AM' : 'PM'}`; }

/** Best 2-hour posting window from measured posts. Returns null unless the sample is large enough. */
function ccBestWindow(posts) {
  const rows = [];
  (posts || []).forEach(p => {
    const t = ccTs(p.published_at);
    if (t === null) return;
    const eng = ['likes', 'comments', 'saved', 'shares'].reduce((a, k) => a + (Number(p[k]) || 0), 0);
    const base = Number(p.views) || Number(p.reach) || 0;
    if (base <= 0) return;
    rows.push({ slot: Math.floor(new Date(t).getHours() / 2) * 2, rate: eng / base });
  });
  if (rows.length < 5) return { enough: false, have: rows.length };
  const slots = new Map();
  rows.forEach(r => { const v = slots.get(r.slot) || { n: 0, sum: 0 }; v.n++; v.sum += r.rate; slots.set(r.slot, v); });
  let best = null;
  slots.forEach((v, slot) => { if (v.n >= 2 && (!best || v.sum / v.n > best.avg)) best = { slot, n: v.n, avg: v.sum / v.n }; });
  if (!best) return { enough: false, have: rows.length };
  return { enough: true, label: `${ccHourLabel(best.slot)}–${ccHourLabel(best.slot + 2)}`, n: best.n, total: rows.length, avgPct: (best.avg * 100).toFixed(1) };
}

/** Rule-based, evidence-backed insights computed locally from workspace data. */
function ccBuildInsights() {
  const out = [];
  const drafts = state.content.filter(c => c.status === 'draft');
  const changes = state.content.filter(c => c.status === 'changes_requested');
  const failed = state.ops?.failed_jobs ?? state.jobs.filter(j => ['failed', 'uncertain', 'dead_letter'].includes(j.status)).length;
  const readyAcc = state.accounts.filter(a => a?.ready).length;
  const scheduledJobs = state.jobs.filter(j => ['scheduled', 'retry'].includes(j.status));
  const scheduledIds = new Set(state.jobs.filter(j => !['failed', 'dead_letter', 'cancelled'].includes(j.status)).map(j => j.content_id));
  const approvedUnscheduled = state.content.filter(c => c.status === 'approved' && !scheduledIds.has(c.id));
  const ahead = ccAhead(scheduledJobs, j => j.run_at || j.scheduled_at);
  const analytics = getAggregatedAnalytics();

  if (!state.accounts.length) out.push({ id: 'connect', p: 95, c: 'var(--yuj-orange)', ic: 'link', title: 'Connect a social account to start publishing', body: 'Nothing can be scheduled until at least one account is connected and ready.', evidence: 'Accounts connected: 0', page: 'settings', cta: 'Open connections' });
  if (failed > 0) out.push({ id: 'failed', p: 100, c: '#F7C25C', ic: 'alert', title: `${failed} post${failed === 1 ? '' : 's'} need${failed === 1 ? 's' : ''} attention`, body: 'These publishing jobs failed or ended in an uncertain state. Check the pipeline before retrying.', evidence: 'Source: publishing jobs', page: 'operations', cta: 'Inspect pipeline' });
  if (drafts.length) {
    const oldest = drafts.map(d => ccTs(d.created_at)).filter(Boolean).sort((a, b) => a - b)[0];
    out.push({ id: 'drafts', p: 90, c: 'var(--yuj-orange)', ic: 'gavel', title: `${drafts.length} draft${drafts.length === 1 ? ' is' : 's are'} waiting for your approval`, body: oldest ? `The oldest has been waiting ${timeAgo(new Date(oldest).toISOString()).replace(' ago', '')}. Nothing publishes until you approve it.` : 'Nothing publishes until you approve it.', evidence: `Review queue: ${drafts.length}`, page: 'reviews', cta: 'Open review queue' });
  }
  if (changes.length) out.push({ id: 'changes', p: 70, c: 'var(--yuj-purple)', ic: 'edit', title: `${changes.length} piece${changes.length === 1 ? '' : 's'} need${changes.length === 1 ? 's' : ''} revisions`, body: 'Reviewers asked for changes before approval.', evidence: `Status: changes requested`, page: 'reviews', cta: 'Review feedback' });
  if (approvedUnscheduled.length) out.push({ id: 'unscheduled', p: 80, c: 'var(--yuj-cyan)', ic: 'calendar', title: `${approvedUnscheduled.length} approved post${approvedUnscheduled.length === 1 ? ' has' : 's have'} no publish time`, body: 'Approved content is ready but not on the calendar yet.', evidence: `Approved, unscheduled: ${approvedUnscheduled.length}`, page: 'calendar', cta: 'Schedule posts' });
  if (readyAcc && state.jobs.some(j => j.status === 'published') && ahead.total === 0 && !scheduledJobs.length) out.push({ id: 'gap', p: 55, c: 'var(--yuj-cyan)', ic: 'clock', title: 'Nothing is scheduled for the next 7 days', body: 'Plan the next batch to keep your publishing rhythm.', evidence: 'Scheduled in next 7 days: 0', page: 'planner', cta: 'Plan content' });
  if (!state.campaigns.some(c => c.status === 'active') && state.accounts.length) out.push({ id: 'campaign', p: 60, c: 'var(--yuj-cyan)', ic: 'megaphone', title: 'No campaign is active', body: 'Activate or create a campaign to give new content a goal.', evidence: `Campaigns: ${state.campaigns.length}`, page: 'campaigns', cta: 'Open campaigns' });

  const win = ccBestWindow(state.insights?.posts);
  if (win.enough) out.push({ id: 'window', p: 50, c: 'var(--yuj-cyan)', ic: 'zap', title: `Your best engagement window so far is ${win.label}`, body: 'Posts published in this window earned the highest average engagement rate. This is a pattern in past posts, not a guarantee.', evidence: `${win.n} of ${win.total} measured posts · avg ${win.avgPct}% engagement`, page: 'analytics', cta: 'View performance' });
  else if (state.insights?.posts?.length) out.push({ id: 'window-wait', p: 15, c: 'var(--yuj-text-2)', ic: 'clock', title: 'Timing insights need more measured posts', body: 'Posting-time patterns appear once at least 5 published posts have reach and engagement data.', evidence: `Measured posts: ${win.have} of 5`, page: 'analytics', cta: 'View performance' });

  const plat = (analytics.platformBreakdown || []).filter(p => p.reach > 0).sort((a, b) => b.reach - a.reach);
  if (plat.length >= 2) out.push({ id: 'platform', p: 40, c: 'var(--yuj-purple)', ic: 'chart', title: `${CC_PLATFORM_LABEL[plat[0].platform] || plat[0].platform} drives ${plat[0].percentage}% of observed reach`, body: 'Share of reach across measured posts in the selected period.', evidence: `${plat[0].posts} post${plat[0].posts === 1 ? '' : 's'} · ${formatNumber(plat[0].reach)} reach`, page: 'analytics', cta: 'Compare platforms' });

  return out.sort((a, b) => b.p - a.p);
}

function ccCopilot(insights, loading) {
  const head = (tag) => `<div class="cc-panel-head"><div class="cc-panel-title" id="ccCopilotTitle">${icon('sparkles')} YUJ AI Copilot</div>${tag}</div>`;
  if (loading) return `<section class="cc-panel" aria-busy="true">${head('')}<div class="cc-skel" style="height:46px;margin-bottom:10px"></div><div class="cc-skel" style="height:14px;width:80%;margin-bottom:8px"></div><div class="cc-skel" style="height:14px;width:55%"></div></section>`;
  if (!insights.length) {
    return `<section class="cc-panel" aria-labelledby="ccCopilotTitle">${head('')}
      <div class="cc-empty-mini"><strong>No actions needed right now</strong><span>Insights appear here as drafts, jobs and measured posts come in.</span></div>
      <div class="cc-foot">Computed from your workspace data.</div></section>`;
  }
  const [lead, ...rest] = insights;
  return `
    <section class="cc-panel cc-copilot" aria-labelledby="ccCopilotTitle">
      ${head(`<span class="cc-tag">${insights.length} insight${insights.length === 1 ? '' : 's'}</span>`)}
      <div class="cc-copilot-lead" style="--c:${lead.c}">
        <div class="cc-copilot-icon" aria-hidden="true">${icon(lead.ic)}</div>
        <div>
          <h4>${e(lead.title)}</h4>
          <p>${e(lead.body)}</p>
          <div class="cc-evidence">${e(lead.evidence)}</div>
          <button type="button" class="cc-action" data-action="navigate" data-target="${lead.page}">${e(lead.cta)} ${icon('arrow')}</button>
        </div>
      </div>
      ${rest.length ? `<div class="cc-insight-list">${rest.slice(0, 3).map(r => `
        <button type="button" class="cc-insight-row" style="--c:${r.c}" data-action="navigate" data-target="${r.page}">
          <i aria-hidden="true"></i><span><b>${e(r.title)}</b><small>${e(r.evidence)}</small></span><span aria-hidden="true">${icon('arrow')}</span>
        </button>`).join('')}</div>` : ''}
      <div class="cc-foot">Computed from your workspace data. No external model is called.</div>
    </section>`;
}

const CC_STATUS_COLOR = { draft: 'var(--yuj-orange)', approved: 'var(--yuj-cyan)', published: '#35D69A', changes_requested: '#F7C25C', scheduled: 'var(--yuj-purple)' };

function ccActivity(loading) {
  const items = [...state.content].sort((a, b) => (ccTs(b.created_at) || 0) - (ccTs(a.created_at) || 0));
  const inFlight = state.production.filter(p => ['queued', 'waiting_import', 'dispatched', 'retry', 'rendering', 'accepted'].includes(p.status)).length;
  const live = inFlight > 0 ? `<span class="cc-tag cc-live-tag">Live · ${inFlight} rendering</span>` : '';
  const head = `<div class="cc-panel-head"><div class="cc-panel-title">${icon('layers')} Campaign Activity</div>${live}</div>`;
  if (loading) return `<section class="cc-panel" aria-busy="true">${head}<div class="cc-feed-strip">${Array(5).fill('<div class="cc-skel" style="aspect-ratio:1"></div>').join('')}</div></section>`;
  if (!items.length) {
    return `<section class="cc-panel">${head}<div class="cc-empty-mini"><strong>No creatives yet</strong><span>Drafts and renders appear here as they are created.</span>
      <button type="button" class="btn btn-sm btn-subtle" data-action="navigate" data-target="creative">Open Creative Lab</button></div></section>`;
  }
  const shown = items.slice(0, items.length > 5 ? 4 : 5);
  const more = items.length - shown.length;
  const tiles = shown.map(c => {
    const url = previewUrl(c);
    const camp = state.campaigns.find(x => x.id === c.campaign_id);
    const name = camp?.name || brandName(c.brand) || 'Creative';
    const status = String(c.status || 'draft').replaceAll('_', ' ');
    const plat = c.platform === 'facebook' ? 'facebook' : c.platform === 'linkedin' ? 'linkedin' : 'instagram';
    return `<button type="button" class="cc-tile" data-action="open-review" data-id="${e(c.id)}" style="--c:${CC_STATUS_COLOR[c.status] || 'var(--yuj-text-2)'}" aria-label="${e(`${name}, ${status}. Open review`)}" title="${e(`${name} · ${status}`)}">
      <span class="cc-fallback" aria-hidden="true">${icon(plat)}</span>
      ${url ? `<img src="${e(url)}" alt="${e(c.alt_text || trunc(c.caption || name, 80))}" loading="lazy" onerror="this.remove()" />` : ''}
      <span class="cc-dot" aria-hidden="true"></span></button>`;
  }).join('');
  const moreTile = more > 0 ? `<button type="button" class="cc-tile" data-action="navigate" data-target="reviews" aria-label="${more} more creatives"><span class="cc-more">+${more}</span></button>` : '';
  const events = (Array.isArray(state.ops?.recent_activities) && state.ops.recent_activities.length ? state.ops.recent_activities : (state.auditData?.audit_logs || [])).slice(0, 3);
  return `
    <section class="cc-panel" aria-label="Campaign activity">
      ${head}
      <div class="cc-feed-strip">${tiles}${moreTile}</div>
      ${events.length ? `<ul class="cc-events">${events.map(ev => `<li><span>${e(String(ev.action || ev.event_type || 'activity').replaceAll('_', ' '))}</span><time>${e(timeAgo(ev.created_at || ev.timestamp))}</time></li>`).join('')}</ul>` : ''}
    </section>`;
}

function ccOverviewSkeleton() {
  return `
    <div aria-busy="true" aria-label="Loading Command Center">
      <div class="cc-skel" style="height:230px;border-radius:16px;margin-bottom:20px"></div>
      <div class="cc-skel-grid cc-skel-kpis">${Array(4).fill('<div class="cc-skel" style="height:96px;border-radius:14px"></div>').join('')}</div>
      <div class="cc-skel-grid cc-skel-main"><div class="cc-skel" style="height:340px;border-radius:14px"></div>
        <div class="cc-skel-grid"><div class="cc-skel" style="height:200px;border-radius:14px"></div><div class="cc-skel" style="height:140px;border-radius:14px"></div></div></div>
    </div>`;
}

/** Post-render enhancement: animated counters + pause the radar when off-screen. */
function ccEnhance(root) {
  if (!root || typeof root.querySelectorAll !== 'function') return;
  root.querySelectorAll('[data-count]').forEach(el => {
    const key = el.dataset.countKey || '';
    const to = Number(el.dataset.count);
    const from = ccMotion.kpi.has(key) ? ccMotion.kpi.get(key) : 0;
    ccMotion.kpi.set(key, to);
    if (ccReducedMotion() || from === to || typeof requestAnimationFrame !== 'function' || !Number.isFinite(to)) return;
    const t0 = performance.now(), dur = 700;
    el.textContent = formatNumber(from);
    const step = now => {
      const p = Math.min(1, (now - t0) / dur);
      el.textContent = formatNumber(Math.round(from + (to - from) * (1 - Math.pow(1 - p, 3))));
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
  if (typeof IntersectionObserver === 'function') {
    const radar = root.querySelector('.cc-radar');
    if (ccMotion.io) ccMotion.io.disconnect();
    if (radar) {
      ccMotion.io = new IntersectionObserver(entries => entries.forEach(en => radar.classList.toggle('is-paused', !en.isIntersecting)));
      ccMotion.io.observe(radar);
    }
  }
}

function ccShowPulsePoint(g) {
  if (!g || !g.dataset || typeof document === 'undefined') return;
  const tip = $('pulseTooltipBox');
  if (!tip) return;
  const x = parseFloat(g.dataset.x), y = parseFloat(g.dataset.y);
  tip.style.left = `${Math.max(9, Math.min(91, x / 10))}%`;
  tip.style.top = `${Math.max(4, y / 3)}%`;
  const dt = $('pulseTooltipDate'); if (dt) dt.textContent = g.dataset.date;
  const rows = $('pulseTooltipRows');
  if (rows) rows.innerHTML = ccPulseTipRows(g.dataset);
  document.querySelectorAll('.pulse-point-group.is-active').forEach(n => n.classList.remove('is-active'));
  g.classList.add('is-active');
  state.pulseHoverIndex = Number(g.dataset.index);
}

const CC_SERIES = [
  { key: 'reach', label: 'Reach', color: 'var(--yuj-orange)', cls: 'cc-s-reach' },
  { key: 'views', label: 'Views', color: 'var(--yuj-cyan)', cls: 'cc-s-views' },
  { key: 'eng', label: 'Engagement', color: 'var(--yuj-purple)', cls: 'cc-s-eng' }
];

function ccPulseTipRows(d) {
  const vis = state.pulseSeries || {};
  return CC_SERIES.filter(s => vis[s.key] && d[s.key] !== undefined && d[s.key] !== '').map(s =>
    `<div class="pulse-tooltip-row"><span class="legend-bullet" style="background:${s.color};"></span> ${s.label}: <b>${formatNumber(Number(d[s.key]))}</b></div>`).join('');
}

function ccPulseSeriesData(pts) {
  return pts.map(p => {
    const parts = ['likes', 'comments', 'saved', 'shares'].map(k => p[k]);
    const eng = p.engagements != null ? Number(p.engagements) : (parts.some(v => v != null) ? parts.reduce((a, v) => a + (Number(v) || 0), 0) : null);
    return { ...p, eng, reach: p.reach != null ? Number(p.reach) : null, views: p.views != null ? Number(p.views) : null };
  });
}

function ccPulseLegend() {
  const pts = ccPulseSeriesData(getAggregatedAnalytics().timeSeries || []);
  if (!pts.length) return '';
  if (!state.pulseSeries) state.pulseSeries = { reach: true, views: true, eng: false };
  return `<div class="cc-legend" role="group" aria-label="Chart series">${CC_SERIES.map(s => {
    const has = pts.some(p => p[s.key] != null);
    return `<button type="button" class="cc-legend-btn" style="--c:${s.color}" data-action="pulse-toggle-series" data-series="${s.key}" aria-pressed="${has && state.pulseSeries[s.key] ? 'true' : 'false'}" ${has ? '' : 'disabled title="No data reported for this metric"'}><i></i>${s.label}</button>`;
  }).join('')}</div>`;
}

function renderOverview() {
  const active = state.campaigns.filter(c => c.status === 'active').length;
  const totalBrandsCount = state.ops.total_brands ?? (state.brands?.length || getKnownBrands().length);
  const connectedAccCount = state.ops.accounts_connected ?? state.accounts.filter(a => a.ready).length;
  const drafts = state.content.filter(c => c.status === 'draft').length;
  const changesReqCount = state.content.filter(c => c.status === 'changes_requested').length;
  const publishedCount = state.ops.published ?? state.jobs.filter(j => j.status === 'published').length;
  const failedCount = state.ops.failed_jobs ?? state.jobs.filter(j => ['failed', 'uncertain', 'dead_letter'].includes(j.status)).length;
  const inQueue = state.production.filter(p => ['queued', 'waiting_import', 'dispatched', 'retry', 'rendering', 'accepted'].includes(p.status)).length;
  const scheduled = state.jobs.filter(j => ['scheduled', 'retry'].includes(j.status)).length;
  const totalSlots = state.plans.reduce((acc, p) => acc + (p.slots ? p.slots.length : 0), 0);
  const activeStage = drafts > 0 ? 4 : (inQueue > 0 ? 3 : (scheduled > 0 ? 5 : 1));

  const greeting = (() => {
    const hr = new Date().getHours();
    if (hr < 12) return 'Good morning';
    if (hr < 17) return 'Good afternoon';
    return 'Good evening';
  })();

  const draftsList = state.content.filter(c => c.status === 'draft');
  const featuredDraft = draftsList[0] || state.content[0];
  const featuredJob = state.production[0];
  const featuredCampaign = featuredDraft ? state.campaigns.find(c => c.id === featuredDraft.campaign_id) : (featuredJob ? state.campaigns.find(c => c.id === featuredJob.campaign_id) : null);
  const featuredBrand = featuredDraft?.brand || featuredJob?.brand || featuredCampaign?.brands?.[0] || 'yuj-foundation';
  const featuredTitle = featuredCampaign ? featuredCampaign.name : (featuredDraft?.text ? trunc(featuredDraft.text, 44) : (featuredJob ? 'Creative Production #' + trunc(featuredJob.id, 16) : 'Creative Production Asset'));
  const featuredSub = featuredDraft?.platform ? `${featuredDraft.platform.toUpperCase()} · ${featuredDraft.status === 'draft' ? 'Draft Awaiting Review' : 'Active Content'}` : 'Multi-Channel Asset';
  const featuredPlatform = featuredDraft?.platform || featuredJob?.platform || 'instagram';
  const featuredThumb = (featuredDraft ? previewUrl(featuredDraft) : null) || (env.mode === 'demo' ? 'assets/engine15-sample.png' : '');
  const pendingDecisions = draftsList.slice(0, 3);

  if (state.loading && !state.campaigns.length && !state.content.length && !state.jobs.length && !state.accounts.length) {
    return ccOverviewSkeleton();
  }

  const C = { orange: '#FF762E', cyan: '#00E5C0', purple: '#A78BFA', blue: '#6EA8FF' };
  const campFlow = ccFlow(state.campaigns, c => c.created_at);
  const draftFlow = ccFlow(draftsList, c => c.created_at);
  const prodFlow = ccFlow(state.production, p => p.created_at);
  const ahead = ccAhead(state.jobs.filter(j => ['scheduled', 'retry'].includes(j.status)), j => j.run_at || j.scheduled_at);
  const aheadHtml = scheduled > 0
    ? `<span class="cc-trend" title="${ahead.total} of ${scheduled} scheduled posts are due in the next 7 days">${ahead.total} due next 7d</span>`
    : `<span class="cc-trend">None queued</span>`;

  return `
    <!-- Hero: status + animated orbital radar of connected platforms -->
    <section class="overview-hero-wrap cc-hero" aria-label="Command Center overview">
      <div>
        ${pageHead(
          ccStatusChip(failedCount),
          'Your marketing universe, <span class="hero-highlight">in sync.</span>',
          `${greeting}, ${state.user || 'Workspace Admin'}. From first brief to verified impact: plan, create, approve, publish, and measure across every brand channel.`,
          `
            <button class="btn btn-subtle" data-action="navigate" data-target="planner">${icon('calendar')} Plan Content</button>
            <button class="btn btn-primary" data-action="new-campaign">${icon('plus')} Create Campaign</button>
          `,
          true
        )}
      </div>
      ${ccRadar(state.accounts, env.platformCapabilities)}
    </section>

    <!-- KPI cards: rings are real ratios, trends are real 7-day flows -->
    <div class="cmd-kpi-grid">
      ${ccKpiCard({ key: 'campaigns', page: 'campaigns', title: 'Active Campaigns', value: active, color: C.cyan, ic: 'megaphone',
        ring: ccRing(active, state.campaigns.length, C.cyan, 'megaphone'), flowHtml: ccTrend(campFlow, 'new'),
        spark: ccSpark(campFlow?.buckets, C.cyan), label: `Active campaigns: ${active} of ${state.campaigns.length}. Open campaigns` })}
      ${ccKpiCard({ key: 'approval', page: 'reviews', title: 'Awaiting Approval', value: drafts, color: C.orange, ic: 'clock',
        ring: ccRing(drafts, state.content.length, C.orange, 'clock'), flowHtml: ccTrend(draftFlow, 'new'),
        spark: ccSpark(draftFlow?.buckets, C.orange), label: `Awaiting approval: ${drafts} of ${state.content.length} content items. Open review queue` })}
      ${ccKpiCard({ key: 'inflight', page: 'creative', title: 'In-Flight Creative Jobs', value: inQueue, color: C.purple, ic: 'briefcase',
        ring: ccRing(inQueue, state.production.length, C.purple, 'briefcase'), flowHtml: ccTrend(prodFlow, 'started'),
        spark: ccSpark(prodFlow?.buckets, C.purple), label: `In-flight creative jobs: ${inQueue} of ${state.production.length}. Open Creative Lab` })}
      ${ccKpiCard({ key: 'scheduled', page: 'calendar', title: 'Scheduled Posts', value: scheduled, color: C.blue, ic: 'calendar',
        ring: ccRing(scheduled, state.jobs.length, C.blue, 'calendar'), flowHtml: aheadHtml,
        spark: ccSpark(ahead.buckets, C.blue), label: `Scheduled posts: ${scheduled}. Open calendar` })}
    </div>

    <!-- Extended Portfolio & Queue Telemetry Strip -->
    <div class="stats-grid" style="margin-top:16px;">
      <div class="stat-card" data-action="navigate" data-target="settings" role="button" tabindex="0">
        <div class="stat-top"><span class="stat-label">Total Brands</span><span class="stat-icon">${icon('layers')}</span></div>
        <div class="stat-number">${formatNumber(totalBrandsCount)}</div>
        <div class="stat-sub">${formatNumber(connectedAccCount)} Connected Account(s)</div>
      </div>
      <div class="stat-card" data-action="navigate" data-target="reviews" role="button" tabindex="0">
        <div class="stat-top"><span class="stat-label">Published Posts</span><span class="stat-icon">${icon('circleCheck')}</span></div>
        <div class="stat-number">${formatNumber(publishedCount)}</div>
        <div class="stat-sub">${changesReqCount > 0 ? `${changesReqCount} revision(s) requested` : 'Verified external receipts'}</div>
      </div>
      <div class="stat-card" data-action="navigate" data-target="operations" role="button" tabindex="0">
        <div class="stat-top"><span class="stat-label">Failed / Attention</span><span class="stat-icon">${icon('alert')}</span></div>
        <div class="stat-number">${formatNumber(failedCount)}</div>
        <div class="stat-sub">Queue: ${e(state.ops.queue_health?.worker_status || (isDemo() ? 'ready' : 'monitored'))}</div>
      </div>
      <div class="stat-card" data-action="navigate" data-target="operations" role="button" tabindex="0">
        <div class="stat-top"><span class="stat-label">Recent Activities</span><span class="stat-icon">${icon('activity')}</span></div>
        <div class="stat-number">${formatNumber((state.ops.recent_activities || []).length || (state.auditData?.audit_logs || []).length)}</div>
        <div class="stat-sub">${e((state.ops.recent_activities?.[0]?.action || state.auditData?.audit_logs?.[0]?.action || 'All systems nominal').replaceAll('_', ' '))}</div>
      </div>
    </div>

    <!-- Pulse chart + AI Copilot + Campaign Activity -->
    <div class="cc-main-grid">
      <section class="pulse-panel" aria-labelledby="ccPulseTitle">
        <div class="pulse-header">
          <div class="pulse-title-wrap">
            <div class="pulse-icon-box">${icon('activity')}</div>
            <div class="pulse-title-text">
              <h3 id="ccPulseTitle">Marketing Operations Pulse</h3>
              <p>Reach, views and engagement from published posts</p>
            </div>
          </div>
          <div class="pulse-controls">
            <span class="pulse-sync-pill"><span class="pulse-sync-dot"></span> ${isDemo() ? 'Preview data' : 'Measured data'}</span>
            <button class="btn btn-sm btn-subtle" data-action="pulse-filter">${icon('calendar')} Last ${state.pulsePeriod || 30} Days ▾</button>
          </div>
        </div>
        ${ccPulseLegend()}
        <div class="pulse-chart-container">
          ${renderPulseChart()}
        </div>
      </section>
      <div class="cc-side-stack">
        ${ccCopilot(ccBuildInsights(), state.pulseLoading)}
        ${ccActivity(false)}
      </div>
    </div>

    <!-- Middle Panel 2: Interactive Marketing Pipeline -->
    <div class="pipeline-track-panel">
      <div class="pipeline-track-head">
        <div class="pipeline-track-icon">${icon('layers')}</div>
        <div class="pipeline-track-title">
          <h3>End-to-End Marketing Pipeline</h3>
          <p>Track your content journey in real-time across execution stages</p>
        </div>
      </div>

      <div class="pipeline-steps-rail">
        <div class="pipeline-connecting-wire"></div>

        <!-- Stage 1 -->
        <div class="pipeline-step-node ${activeStage === 1 ? 'active-stage' : ''}" data-action="navigate" data-target="campaigns" title="Go to Brief & Strategy">
          <div class="pipeline-node-icon" style="background: linear-gradient(135deg, #FF873E, #E06822);">
            ${icon('edit')}
          </div>
          <div class="pipeline-node-text">
            <strong>1. Brief & Strategy</strong>
            <small>${formatNumber(active)} Active</small>
            <span class="pipeline-node-badge ${activeStage === 1 ? 'active' : 'idle'}">${activeStage === 1 ? 'Active Stage' : `${formatNumber(state.campaigns.length)} Total`}</span>
          </div>
        </div>

        <!-- Stage 2 -->
        <div class="pipeline-step-node ${activeStage === 2 ? 'active-stage' : ''}" data-action="navigate" data-target="planner" title="Go to Content Planning">
          <div class="pipeline-node-icon" style="background: linear-gradient(135deg, #27C7C1, #18A8A2);">
            ${icon('grid')}
          </div>
          <div class="pipeline-node-text">
            <strong>2. Content Planning</strong>
            <small>${formatNumber(totalSlots || state.plans.length)} Planned Slots</small>
            <span class="pipeline-node-badge ${activeStage === 2 ? 'active' : 'idle'}">${activeStage === 2 ? 'Active Stage' : `${formatNumber(state.plans.length)} Plans`}</span>
          </div>
        </div>

        <!-- Stage 3 -->
        <div class="pipeline-step-node ${activeStage === 3 ? 'active-stage' : ''}" data-action="navigate" data-target="creative" title="Go to Engine15 Render">
          <div class="pipeline-node-icon" style="background: linear-gradient(135deg, #F2BD59, #D99E28);">
            ${icon('sparkles')}
          </div>
          <div class="pipeline-node-text">
            <strong>3. Engine15 Render</strong>
            <small>${formatNumber(inQueue)} In-Flight</small>
            <span class="pipeline-node-badge ${activeStage === 3 ? 'active' : 'idle'}">${activeStage === 3 ? 'Active Stage' : (inQueue > 0 ? 'Rendering' : 'Ready')}</span>
          </div>
        </div>

        <!-- Stage 4 -->
        <div class="pipeline-step-node ${activeStage === 4 ? 'active-stage' : ''}" data-action="navigate" data-target="reviews" title="Go to Human Review">
          <div class="pipeline-node-icon" style="background: linear-gradient(135deg, #A17CF5, #7D52DF);">
            ${icon('shield')}
          </div>
          <div class="pipeline-node-text">
            <strong>4. Human Review</strong>
            <small>${formatNumber(drafts)} Pending Gate</small>
            <span class="pipeline-node-badge ${activeStage === 4 ? 'active' : 'idle'}">${activeStage === 4 ? 'Active Stage' : (drafts > 0 ? 'Requires Action' : 'Clear')}</span>
          </div>
        </div>

        <!-- Stage 5 -->
        <div class="pipeline-step-node ${activeStage === 5 ? 'active-stage' : ''}" data-action="navigate" data-target="calendar" title="Go to Meta Publish">
          <div class="pipeline-node-icon" style="background: linear-gradient(135deg, #35D69A, #20AB74);">
            ${icon('send')}
          </div>
          <div class="pipeline-node-text">
            <strong>5. Meta Publish</strong>
            <small>${formatNumber(scheduled)} Scheduled</small>
            <span class="pipeline-node-badge ${activeStage === 5 ? 'active' : 'idle'}">${activeStage === 5 ? 'Active Stage' : `${formatNumber(state.jobs.filter(j => j.status === 'published').length)} Live`}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Bottom Row: Creative Production Workbench (60%) & Needs Your Decision (40%) -->
    <div class="overview-lower-grid">
      <!-- Left: Creative Production Workbench -->
      <div class="workbench-panel">
        <div class="workbench-header">
          <div class="workbench-header-left">
            <span style="color:#FF873E;">${icon('sparkles')}</span>
            <span>Creative Production Workbench</span>
          </div>
          <button class="panel-link" data-action="navigate" data-target="creative">View All →</button>
        </div>

        ${(featuredDraft || featuredJob) ? `
          <div class="workbench-split-card" data-action="navigate" data-target="${featuredDraft ? 'reviews' : 'creative'}" style="cursor:pointer;">
            <div class="workbench-thumb-box" style="position:relative; overflow:hidden; border-radius:8px; background:#121822; display:flex; align-items:center; justify-content:center; min-height:140px;">
              ${featuredThumb ? `
                <img src="${e(featuredThumb)}" alt="Asset preview" style="width:100%; height:100%; object-fit:cover;" />
              ` : `
                <div style="width:100%; height:100%; background:linear-gradient(135deg, #202834, #131822); display:flex; flex-direction:column; align-items:center; justify-content:center; color:var(--text-dim); gap:6px; padding:12px; text-align:center;">
                  <span style="color:#FF873E; font-size:24px;">${icon('sparkles')}</span>
                  <span style="font-size:12px; font-weight:600; color:var(--text-secondary);">${e(brandName(featuredBrand))}</span>
                  <span style="font-size:10px; text-transform:uppercase; letter-spacing:0.06em;">${e(featuredPlatform)}</span>
                </div>
              `}
            </div>

            <div class="workbench-meta-info">
              <span class="workbench-meta-brand">${e(brandName(featuredBrand).toUpperCase())}</span>
              <div class="workbench-meta-title">${e(featuredTitle)}</div>
              <div class="workbench-meta-sub">${e(featuredSub)}</div>
              <div class="workbench-meta-channels">
                <span class="platform-pill-icon" title="${e(featuredPlatform)}">${icon(featuredPlatform === 'facebook' ? 'facebook' : featuredPlatform === 'linkedin' ? 'linkedin' : 'instagram')}</span>
                <span class="status-pill-ready">${featuredDraft ? (featuredDraft.status === 'draft' ? 'Pending Approval' : 'Approved') : (featuredJob?.status || 'Active')}</span>
              </div>
            </div>
          </div>
        ` : `
          <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:140px; text-align:center; padding:16px; color:var(--text-dim); gap:6px; background:rgba(255,255,255,0.02); border-radius:8px; border:1px dashed var(--border-subtle);">
            <span style="color:#FF873E; font-size:22px;">${icon('sparkles')}</span>
            <strong style="color:var(--text); font-size:13.5px;">No In-Flight Creative Jobs</strong>
            <span style="font-size:12px;">Trigger an Engine15 composition from Content Planner to view drafts here.</span>
          </div>
        `}
      </div>

      <!-- Right: Needs Your Decision -->
      <div class="decisions-panel">
        <div class="decisions-header">
          <div class="decisions-header-left">
            <span style="color:#FF873E;">${icon('gavel')}</span>
            <span>Needs Your Decision</span>
          </div>
          <button class="panel-link" data-action="navigate" data-target="reviews">View All →</button>
        </div>

        ${pendingDecisions.length > 0 ? `
          <div class="decisions-list">
            ${pendingDecisions.map(d => {
              const camp = state.campaigns.find(c => c.id === d.campaign_id);
              const title = camp ? camp.name : (d.brand ? brandName(d.brand) : 'Marketing Content Draft');
              const sub = d.text ? trunc(d.text, 50) : (d.caption ? trunc(d.caption, 50) : 'Content awaiting human approval');
              const time = timeAgo(d.created_at);
              return `
                <div class="decision-card-row">
                  <div class="decision-thumb-preview" style="background:linear-gradient(135deg, rgba(255,135,62,0.12), rgba(39,199,193,0.12)); border:1px solid rgba(255,135,62,0.25); display:flex; align-items:center; justify-content:center; color:#FF873E;">
                    ${icon(d.platform === 'facebook' ? 'facebook' : d.platform === 'linkedin' ? 'linkedin' : 'instagram')}
                  </div>
                  <div class="decision-info-col">
                    <div class="decision-info-title">${e(title)}</div>
                    <div class="decision-info-sub">${e(sub)}</div>
                  </div>
                  <div class="decision-time-meta">${icon('clock')} ${e(time)}</div>
                  <button class="btn btn-sm btn-primary" data-action="open-review" data-id="${e(d.id)}">Review</button>
                </div>
              `;
            }).join('')}
          </div>
        ` : `
          <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:140px; text-align:center; padding:16px; color:var(--text-dim); gap:6px; background:rgba(255,255,255,0.02); border-radius:8px; border:1px dashed var(--border-subtle);">
            <span style="color:#35D69A; font-size:22px;">${icon('circleCheck')}</span>
            <strong style="color:var(--text); font-size:13.5px;">Review Queue Clear</strong>
            <span style="font-size:12px;">All content drafts have been reviewed and approved.</span>
          </div>
        `}
      </div>
    </div>
  `;
}

// --------------------------------------------------------------------------
// 9. SCREEN 2: CAMPAIGNS MODULE
// --------------------------------------------------------------------------
function renderCampaigns() {
  const chosenBrand = state.brandFilter;
  const statusFilter = state.campaignStatusFilter || 'all';

  let campaigns = Array.isArray(state.campaigns) ? state.campaigns : [];
  if (chosenBrand !== 'all') {
    campaigns = campaigns.filter(c => (c.brands || []).includes(chosenBrand));
  }
  if (statusFilter !== 'all') {
    campaigns = campaigns.filter(c => c.status === statusFilter);
  }

  const isGrid = state.campaignsViewMode === 'grid';

  return pageHead(
    'STRATEGIC INITIATIVES',
    'Campaign Portfolio & Intent.',
    'Manage your strategic marketing initiatives, brand alignment, and lifecycle state.',
    `
      <button class="btn btn-primary" data-action="new-campaign">${icon('plus')} Create Campaign</button>
    `
  ) + `
    <!-- Filters & View Options -->
    <div class="filter-strip" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:20px;">
      <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
        <select class="select" id="campaignBrandFilter" aria-label="Filter campaigns by brand">
          <option value="all">All YUJ Brands</option>
          ${[...new Set(state.accounts.map(a => a.brand))].map(b => `
            <option value="${e(b)}" ${chosenBrand === b ? 'selected' : ''}>${e(brandName(b))}</option>
          `).join('')}
        </select>

        <select class="select" id="campaignStatusFilter" aria-label="Filter campaigns by status">
          <option value="all" ${statusFilter === 'all' ? 'selected' : ''}>All Statuses</option>
          <option value="active" ${statusFilter === 'active' ? 'selected' : ''}>Active</option>
          <option value="draft" ${statusFilter === 'draft' ? 'selected' : ''}>Draft</option>
          <option value="paused" ${statusFilter === 'paused' ? 'selected' : ''}>Paused</option>
          <option value="completed" ${statusFilter === 'completed' ? 'selected' : ''}>Completed</option>
        </select>

        <span class="muted">${campaigns.length} campaign${campaigns.length === 1 ? '' : 's'} ${isDemo() ? '· illustrative' : ''}</span>
      </div>

      <div style="display:flex; gap:6px;">
        <button type="button" class="btn btn-sm ${isGrid ? 'btn-soft' : 'btn-subtle'}" data-action="toggle-campaign-view" data-mode="grid" title="Grid layout">
          ${icon('grid')}
        </button>
        <button type="button" class="btn btn-sm ${!isGrid ? 'btn-soft' : 'btn-subtle'}" data-action="toggle-campaign-view" data-mode="list" title="List layout">
          ${icon('overview')}
        </button>
      </div>
    </div>

    <!-- Campaign Cards (Grid or List) -->
    <div class="${isGrid ? 'media-card-grid' : 'wide-list'}">
      ${campaigns.length ? campaigns.map(c => {
        const slots = (state.plans || []).filter(p => p.campaign_id === c.id).flatMap(p => p.slots || []);
        const posts = (state.jobs || []).filter(p => (p.campaign_id || (state.content || []).find(x => x.id === p.content_id)?.campaign_id) === c.id);
        const objLabel = String(c.objective || 'awareness');
        const avatarClass = objLabel === 'sales' ? 'gold' : objLabel === 'trust' ? 'clay' : '';
        const avatarIcon = objLabel === 'sales' ? icon('trend') : objLabel === 'trust' ? icon('shield') : icon('target');

        if (isGrid) {
          return `
            <article class="panel panel-pad" style="display:flex; flex-direction:column; justify-content:space-between;">
              <div>
                <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px;">
                  <div class="list-avatar ${avatarClass}" style="width:40px; height:40px;">${avatarIcon}</div>
                  ${tag(c.status)}
                </div>
                <h3 style="font-size:18px; margin:0 0 6px; font-weight:750; color:var(--text-primary);">${e(c.name)}</h3>
                <p style="font-size:14.5px; color:var(--text-muted); margin:0 0 14px;">
                  ${e(objLabel.charAt(0).toUpperCase() + objLabel.slice(1))} objective · ${e((c.brands || []).map(brandName).join(' + '))}
                </p>
                <div class="list-meta" style="flex-direction:column; align-items:flex-start; gap:6px; margin-bottom:18px;">
                  <span>${icon('grid')} ${slots.length} editorial slot(s)</span>
                  <span>${icon('send')} ${posts.length} publishing job(s)</span>
                  <span>Created ${dateLabel(c.created_at)}</span>
                </div>
              </div>
              <div style="display:flex; gap:8px; align-items:center; border-top:1px solid var(--border-subtle); padding-top:14px;">
                <button class="btn btn-sm btn-subtle" data-action="focus-campaign" data-id="${e(c.id)}" style="flex:1;">
                  Open Plan →
                </button>
                ${c.status === 'draft' ? `
                  <button class="btn btn-sm btn-soft" data-action="campaign-transition" data-id="${e(c.id)}" data-status="active">Activate</button>
                ` : c.status === 'active' ? `
                  <button class="btn btn-sm btn-subtle" data-action="campaign-transition" data-id="${e(c.id)}" data-status="paused">${icon('pause')} Pause</button>
                ` : c.status === 'paused' ? `
                  <button class="btn btn-sm btn-soft" data-action="campaign-transition" data-id="${e(c.id)}" data-status="active">${icon('play')} Resume</button>
                ` : ''}
              </div>
            </article>
          `;
        }

        return `
          <article class="list-card">
            <div class="list-avatar ${avatarClass}">${avatarIcon}</div>
            <div class="list-main">
              <h3>${e(c.name)} ${tag(c.status)}</h3>
              <p>${e(objLabel.charAt(0).toUpperCase() + objLabel.slice(1))} objective · ${e((c.brands || []).map(brandName).join(' + '))}</p>
              <div class="list-meta">
                <span>${icon('grid')} ${slots.length} editorial slots</span>
                <span>${icon('send')} ${posts.length} publishing jobs</span>
                <span>Created ${dateLabel(c.created_at)}</span>
              </div>
            </div>
            <div class="list-actions">
              <button class="btn btn-sm btn-subtle" data-action="focus-campaign" data-id="${e(c.id)}">Open Plan →</button>
              ${c.status === 'draft' ? `
                <button class="btn btn-sm btn-soft" data-action="campaign-transition" data-id="${e(c.id)}" data-status="active">Activate</button>
              ` : c.status === 'active' ? `
                <button class="btn btn-sm btn-subtle" data-action="campaign-transition" data-id="${e(c.id)}" data-status="paused">${icon('pause')} Pause</button>
              ` : c.status === 'paused' ? `
                <button class="btn btn-sm btn-soft" data-action="campaign-transition" data-id="${e(c.id)}" data-status="active">${icon('play')} Resume</button>
              ` : ''}
            </div>
          </article>
        `;
      }).join('') : empty('No campaigns match this filter', 'Create your first marketing campaign to begin editorial planning.', `<button class="btn btn-primary" data-action="new-campaign">${icon('plus')} New Campaign</button>`)}
    </div>

    <!-- Safety Warning Notice -->
    <div class="notice info" style="margin-top:24px;">
      ${icon('info')}
      <div>
        <b>Campaign Safety Invariant:</b> Pausing a campaign holds queued jobs; in-flight publishing jobs must finish before pause is complete. Resuming does not automatically unleash held jobs.
      </div>
    </div>
  `;
}

// --------------------------------------------------------------------------
// 10. SCREEN 3: CONTENT PLANNER
// --------------------------------------------------------------------------
function renderPlanner() {
  const selected = state.selectedCampaign;
  const campaign = state.campaigns.find(c => c.id === selected);
  const plans = state.plans.filter(p => !selected || p.campaign_id === selected);
  const allKnown = getKnownBrands();
  const brands = campaign?.brands?.length ? campaign.brands : allKnown;
  const selectedBrand = brands.includes(state.plannerBrand) ? state.plannerBrand : (brands[0] || allKnown[0] || '');
  const { brand: activeBrandObj, profile: activeProfile } = getBrandProfileFields(selectedBrand);
  const availablePlatforms = [...new Set(state.accounts.filter(a => a.brand === selectedBrand).map(a => a.platform))];
  const platform = availablePlatforms.includes(state.plannerPlatform) ? state.plannerPlatform : (availablePlatforms[0] || 'instagram');
  const wk = startWeek(addDays(new Date(), 7));
  const strat = state.activeStrategy && (!selectedBrand || state.activeStrategy.brand_id === activeBrandObj.id || state.activeStrategy.brand_id === selectedBrand)
    ? state.activeStrategy
    : (state.strategies || []).find(s => s.brand_id === activeBrandObj.id || s.brand_id === selectedBrand);
  const learn = state.learning || computeDemoLearning(activeBrandObj.id);

  return pageHead(
    'EDITORIAL & AI STRATEGY ARCHITECTURE',
    'Plan the story before the pixels.',
    'Generate brand-isolated monthly & weekly AI marketing strategies, populate editorial slots, and pass briefs into Creative Lab.',
    `
      <button class="btn btn-subtle" data-action="edit-brand-profile" data-id="${e(activeBrandObj.id)}">${icon('sliders')} Brand Profile</button>
      <button class="btn btn-subtle" data-action="navigate" data-target="campaigns">${icon('target')} Switch Campaign</button>
      <button class="btn btn-primary" data-action="open-bulk-auto-queue">${icon('calendar')} Bulk 7-Day Auto-Queue</button>
    `
  ) + `
    <!-- Brand Profile Grounding Banner (Strict Single-Brand Context) -->
    <section class="panel panel-pad" style="margin-bottom:20px;">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:14px; flex-wrap:wrap;">
        <div>
          <div class="eyebrow">ACTIVE BRAND INTELLIGENCE CONTEXT (ISOLATED)</div>
          <h3 style="margin:2px 0 6px; font-size:17px;">${e(activeBrandObj.name)} · <span class="muted">${e(activeProfile.industry || 'Industry unset')}</span></h3>
          <p class="muted" style="font-size:13.5px; margin:0;">
            <b>Audience:</b> ${e(activeProfile.target_audience || 'Configure target audience')} ·
            <b>Voice:</b> ${e(activeProfile.brand_voice || 'Configure voice')} ·
            <b>Language:</b> ${e((activeProfile.preferred_language || 'en').toUpperCase())}
          </p>
          <div style="display:flex; flex-wrap:wrap; gap:6px; margin-top:8px;">
            ${(activeProfile.content_pillars || []).map(p => `<span class="tag">${e(p)}</span>`).join('') || '<span class="tag warn">Add content pillars in Brand Profile</span>'}
            ${activeProfile.content_restrictions ? `<span class="tag warn">Restrictions active</span>` : ''}
          </div>
        </div>
        <button type="button" class="btn btn-sm btn-subtle" data-action="edit-brand-profile" data-id="${e(activeBrandObj.id)}">Configure ${e(activeBrandObj.name)}</button>
      </div>
    </section>

    <div class="section-grid" style="display:grid; grid-template-columns:minmax(0,1.4fr) minmax(320px,1fr); gap:24px;">
      <!-- Weekly Composer -->
      <section class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>New Weekly Content Brief</h2>
            <p>Saved topics become proposed slots ready for creative generation</p>
          </div>
          ${tag(campaign?.status || 'Select Campaign')}
        </div>

        <form id="weeklyPlanForm" class="form-stack">
          <label class="form-label" for="planCampaignSelect">
            Target Campaign
            <select name="campaign_id" id="planCampaignSelect" required>
              ${state.campaigns.map(c => `
                <option value="${e(c.id)}" ${c.id === selected ? 'selected' : ''}>${e(c.name)} · ${e(c.status)}</option>
              `).join('')}
            </select>
          </label>

          <div class="form-row">
            <label class="form-label" for="planBrandSelect">
              Brand
              <select name="brand" id="planBrandSelect" required>
                ${brands.map(b => `
                  <option value="${e(b)}" ${b === selectedBrand ? 'selected' : ''}>${e(brandName(b))}</option>
                `).join('')}
              </select>
            </label>
            <label class="form-label" for="planPlatformSelect">
              Platform Channel
              <select name="platform" id="planPlatformSelect">
                ${(availablePlatforms.length ? availablePlatforms : ['instagram']).map(p => `
                  <option value="${e(p)}" ${p === platform ? 'selected' : ''}>${e(p)}</option>
                `).join('')}
              </select>
            </label>
          </div>

          <label class="form-label" for="planStartDate">
            Week Beginning (Asia/Kolkata)
            <input type="date" id="planStartDate" name="week_start" min="${localISO(new Date())}" value="${e(state.plannerWeek || localISO(wk))}" required />
          </label>

          <label class="form-label" for="planTopics">
            Editorial Topic Slots · 1 to 7 lines
            <textarea name="topics" id="planTopics" rows="5" required maxlength="1400" placeholder="Example:\nWhy attention matters in daily learning\nWhat life education means for family discussions\nPractical questions parents can ask">${e(state.plannerTopics || '')}</textarea>
            <small>Supply 1–7 topic lines. AI suggestions are editable drafts, never auto-approved.</small>
          </label>

          <div style="display:flex; justify-content:space-between; gap:10px; flex-wrap:wrap; margin-top:8px;">
            <button type="button" class="btn btn-subtle" data-action="suggest-topics">
              ${icon('sparkles')} Suggest Topic Angles
            </button>
            <button type="submit" class="btn btn-primary" ${!campaign || !['draft', 'active'].includes(campaign.status) ? 'disabled' : ''}>
              Save Editorial Plan ${icon('arrow')}
            </button>
          </div>
        </form>
      </section>

      <!-- AI Content Strategy Generator -->
      <aside class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>AI Content Strategy Engine</h2>
            <p>Monthly &amp; weekly pillars mapped to marketing objectives</p>
          </div>
          <span class="tag">${icon('sparkles')} Strategy OS</span>
        </div>

        <form id="strategyGeneratorForm" class="form-stack">
          <input type="hidden" name="brand_id" value="${e(activeBrandObj.id)}" />
          <input type="hidden" name="campaign_id" value="${e(campaign?.id || '')}" />

          <div class="form-row">
            <label class="form-label" for="stratHorizonSelect">
              Planning Horizon
              <select id="stratHorizonSelect" name="horizon">
                <option value="monthly">Monthly Strategy (12 items / 4 wks)</option>
                <option value="weekly">Weekly Calendar (5 items)</option>
              </select>
            </label>
            <label class="form-label" for="stratObjSelect">
              Marketing Objective
              <select id="stratObjSelect" name="objective">
                ${['awareness', 'trust', 'engagement', 'lead', 'sales', 'enrollment'].map(o => `<option value="${o}" ${campaign?.objective === o ? 'selected' : ''}>${o.charAt(0).toUpperCase() + o.slice(1)}</option>`).join('')}
              </select>
            </label>
          </div>

          <label class="form-label" for="stratFocusInput">
            Focus Theme / Product (Optional)
            <input type="text" id="stratFocusInput" name="focus_topic" maxlength="250" placeholder="e.g. Weekend Parent Inquiry or Crack-Prevention" />
          </label>

          <div class="notice info" style="font-size:12.5px;">
            ${icon('chart')}
            <div>
              <b>Learning Input:</b> Top theme <i>${e(learn.top_themes?.[0]?.theme || 'Accumulating')}</i>
              ${learn.repetitive_topics?.length ? ` · Avoiding ${learn.repetitive_topics.length} repetitive angle(s)` : ''}.
              <div class="muted" style="margin-top:2px;">Correlational history only — not causal proof.</div>
            </div>
          </div>

          <button type="submit" class="btn btn-primary btn-full">
            ${icon('sparkles')} Generate ${e(activeBrandObj.name)} Strategy
          </button>
        </form>
      </aside>
    </div>

    ${strat ? `
      <section class="panel panel-pad" style="margin-top:24px;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:12px; flex-wrap:wrap; margin-bottom:14px;">
          <div>
            <div class="eyebrow">${e(strat.horizon.toUpperCase())} STRATEGY · ${e(strat.brand_name || activeBrandObj.name)}</div>
            <h2 style="margin:2px 0 4px;">${e(strat.title)}</h2>
            <p class="muted" style="margin:0; font-size:13px;">Themes: ${(strat.campaign_themes || []).map(t => e(t)).join(' · ')}</p>
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <span class="tag">${e(strat.generation_source || 'engine')}</span>
            <button type="button" class="btn btn-sm btn-soft" data-action="load-strategy-to-plan">Load First 7 into Editorial Plan</button>
          </div>
        </div>

        <div class="media-card-grid">
          ${(strat.items || []).map((item, idx) => `
            <article class="media-card" style="padding:14px; display:flex; flex-direction:column; gap:8px;">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; flex-wrap:wrap;">
                <span class="tag good">${e(String(item.category || '').replaceAll('_', ' '))}</span>
                <span class="tag">${e(String(item.recommended_format || 'image').toUpperCase())}</span>
                <span class="muted" style="font-size:11.5px;">Wk ${e(item.week_number || 1)} · ${e(item.suggested_day)}</span>
              </div>
              <b style="font-size:14.5px; color:var(--text-primary);">${e(item.topic)}</b>
              <div style="font-size:12.5px; color:var(--text-muted);">
                <b>Pillar:</b> ${e(item.pillar)}<br/>
                <b>Objective:</b> ${e(item.marketing_objective)}
              </div>
              <button type="button" class="btn btn-sm btn-subtle" style="margin-top:auto;" data-action="brief-from-strategy" data-index="${idx}">
                ${icon('sparkles')} Open Creative Brief →
              </button>
            </article>
          `).join('')}
        </div>
      </section>
    ` : ''}

    <!-- Saved Slots List -->
    <div class="section-heading" style="margin-top:32px; display:flex; justify-content:space-between; align-items:center;">
      <div>
        <h2>Saved Editorial Slots</h2>
        <p>${e(campaign?.name || 'Select a campaign')} · ${plans.reduce((n, p) => n + (p.slots?.length || 0), 0)} planned slot(s)</p>
      </div>
      <button class="btn btn-sm btn-subtle" data-action="refresh">${icon('refresh')} Refresh Slots</button>
    </div>

    <div class="slot-list" style="display:grid; gap:10px; margin-top:14px;">
      ${plans.length ? plans.flatMap(p => (p.slots || []).map(slot => {
        const production = state.production.find(j => j.slot_id === slot.id);
        return `
          <article class="timeline-slot panel" style="padding:16px 20px; display:flex; gap:16px; align-items:center;">
            <div class="slot-time" style="min-width:85px; text-align:center; padding:8px; border-radius:var(--radius-md); background:var(--bg-surface-elevated);">
              <div style="font-weight:750; font-size:14px;">${e(dateLabel(slot.scheduled_at, { day: 'numeric', month: 'short' }))}</div>
              <div class="muted" style="font-size:12.5px;">${new Date(slot.scheduled_at).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })}</div>
            </div>
            <div class="slot-main" style="flex:1;">
              <b style="font-size:16px; color:var(--text-primary);">${e(slot.topic)}</b>
              <p style="font-size:14px; color:var(--text-muted); margin:4px 0 0;">
                ${e(brandName(slot.brand))} · ${e(slot.platform)} · ${e(slot.evidence?.replaceAll('_', ' ') || 'editorial slot')}
              </p>
              <div style="margin-top:6px;">${tag(production?.status || slot.state)}</div>
            </div>
            <div class="slot-actions">
              ${!production && slot.state === 'proposed' ? (
                !isDemo() && Array.isArray(state.renderer?.brands) && !state.renderer.brands.includes(slot.brand)
                  ? `<button class="btn btn-sm btn-soft" data-action="brief-from-slot" data-id="${e(slot.id)}">${icon('sparkles')} AI Brief →</button>`
                  : `<button class="btn btn-sm btn-soft" data-action="request-render" data-id="${e(slot.id)}">${icon('sparkles')} Generate Creative</button>`
              ) : production?.content_id ? `
                <button class="btn btn-sm btn-subtle" data-action="open-review" data-id="${e(production.content_id)}">Review Draft →</button>
              ` : `
                <button class="btn btn-sm btn-subtle" data-action="navigate" data-target="creative">Track Render →</button>
              `}
            </div>
          </article>
        `;
      })).join('') : empty('No saved editorial slots yet', 'Compose a weekly brief or load an AI strategy above to establish editorial topics for production.')}
    </div>
  `;
}

// --------------------------------------------------------------------------
// 11. SCREEN 4: CREATIVE LAB (VISUAL CENTERPIECE)
// --------------------------------------------------------------------------
function renderCreative() {
  const pending = state.production.filter(p => ['queued', 'waiting_import', 'retry', 'dispatched', 'rendering'].includes(p.status)).length;
  const imported = state.production.filter(p => p.status === 'imported').length;
  const jobs = state.production.slice().sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
  const sample = env.mode === 'demo' ? 'assets/engine15-sample.png' : state.content.map(c => previewUrl(c)).find(Boolean);

  return pageHead(
    'YUJ STUDIO V2.5 / ENGINE15',
    'A canvas for verified ideas.',
    'Deterministic, brand-safe archetype composition with human-verified facts and zero-diffusion compliance.',
    `
      <button class="btn btn-subtle" data-action="navigate" data-target="reviews">${icon('check')} Review Drafts</button>
      <button class="btn btn-primary" data-action="navigate" data-target="planner">${icon('plus')} Request Creative</button>
    `
  ) + `
    <!-- Integrated Creative Studio Hero -->
    <div class="creative-hero">
      <section class="panel creative-workbench">
        <div class="panel-head">
          <div>
            <h2>Integrated Creative Pipeline</h2>
            <p>From editorial brief → deterministic canvas render → unapproved draft</p>
          </div>
          <span class="tag good">${icon('circleCheck')} Engine15 Renderer</span>
        </div>
        <div class="step-list">
          ${[
            ['Brief Received', 'Campaign slot provides the verified editorial subject.'],
            ['Composition Selected', 'Archetype layout, verified facts injection & brand palette.'],
            ['Rendered & Quality-Checked', 'Deterministic canvas rendering with text collision audits.'],
            ['Draft Imported to Social Studio', 'A successful render creates an unapproved draft record.'],
            ['Human Approval Gate', 'Publishing cannot be executed automatically by the renderer.']
          ].map((x, i) => `
            <div class="step-row">
              <span class="step-index">${i + 1}</span>
              <div>
                <strong>${x[0]}</strong>
                <small>${x[1]}</small>
              </div>
              ${i === 4 ? '<span class="tag good">Required</span>' : ''}
            </div>
          `).join('')}
        </div>
        <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:22px;">
          <span class="pill">${pending} Active Request(s)</span>
          <span class="pill good">${imported} Imported Draft(s)</span>
          <span class="pill warn">Diffusion Off (Verified Facts Mode)</span>
        </div>
      </section>

      <!-- Aspect-Ratio Canvas Preview -->
      <div class="creative-preview-large">
        ${sample ? `
          <img src="${e(sample)}" alt="Genuine Engine15 sample output" />
        ` : `
          <div class="faux-preview green">
            <span class="faux-brand">YUJ DESIGN ENGINE</span>
            <div class="faux-title">Original Engine.<br/>Original Ideas.</div>
            <div class="faux-bottom">CREATIVE PRODUCTION CANVAS</div>
          </div>
        `}
        <div class="image-overlay">
          <span>${isDemo() ? 'GENUINE ENGINE15 SAMPLE' : 'CREATIVE PREVIEW'}</span>
          <strong>${isDemo() ? 'SAMPLE' : 'NO AUTO-PUBLISH'}</strong>
        </div>
      </div>
    </div>

    <!-- AI Creative Intelligence & Multi-Style Caption Studio -->
    <div class="section-heading" style="display:flex; justify-content:space-between; align-items:center; margin-top:24px;">
      <div>
        <h2>AI Creative Intelligence &amp; Caption Lab</h2>
        <p>Generate format-specific briefs (Reels, Single Image, Carousel, Stories) &amp; 7 caption approaches in the selected brand voice</p>
      </div>
      <span class="tag good">${icon('shield')} Enters Review Queue as Draft</span>
    </div>

    <section class="panel panel-pad" style="margin-top:12px;">
      <form id="creativeBriefForm" class="form-stack">
        <div class="intel-grid-2">
          <label class="form-label" for="cbBrandSelect">
            Brand Profile (Strictly Isolated)
            <select id="cbBrandSelect" name="brand_id" required>
              ${getKnownBrands().map(b => {
                const { brand } = getBrandProfileFields(b);
                return `<option value="${e(brand.id)}" ${state.intelBrand === brand.id || state.intelBrand === b ? 'selected' : ''}>${e(brand.name)}</option>`;
              }).join('')}
            </select>
          </label>
          <label class="form-label" for="cbCampaignSelect">
            Campaign Link (Optional)
            <select id="cbCampaignSelect" name="campaign_id">
              <option value="">Standalone Creative</option>
              ${state.campaigns.map(c => `<option value="${e(c.id)}" ${state.selectedCampaign === c.id ? 'selected' : ''}>${e(c.name)}</option>`).join('')}
            </select>
          </label>
        </div>

        <div class="intel-grid-2">
          <label class="form-label" for="cbFormatSelect">
            Instagram Format
            <select id="cbFormatSelect" name="format_type">
              <option value="reel" ${(state.briefFormat || 'reel') === 'reel' ? 'selected' : ''}>Instagram Reel / Short Video (9:16)</option>
              <option value="image" ${state.briefFormat === 'image' ? 'selected' : ''}>Single Image Post (4:5 Portrait)</option>
              <option value="carousel" ${state.briefFormat === 'carousel' ? 'selected' : ''}>Carousel (Swipeable Slides)</option>
              <option value="story" ${state.briefFormat === 'story' ? 'selected' : ''}>Instagram Story (Interactive)</option>
              <option value="short_form_video" ${state.briefFormat === 'short_form_video' ? 'selected' : ''}>YouTube Shorts / Vertical Video</option>
              <option value="text" ${state.briefFormat === 'text' ? 'selected' : ''}>Text Post (LinkedIn / Facebook)</option>
            </select>
          </label>
          <label class="form-label" for="cbLanguageSelect">
            Output Language
            <select id="cbLanguageSelect" name="language">
              <option value="">Use Brand Preferred Language</option>
              <option value="en" ${state.briefLanguage === 'en' ? 'selected' : ''}>English (en)</option>
              <option value="hi" ${state.briefLanguage === 'hi' ? 'selected' : ''}>Hindi (hi)</option>
              <option value="hinglish" ${state.briefLanguage === 'hinglish' ? 'selected' : ''}>Hinglish</option>
              <option value="es" ${state.briefLanguage === 'es' ? 'selected' : ''}>Spanish (es)</option>
              <option value="fr" ${state.briefLanguage === 'fr' ? 'selected' : ''}>French (fr)</option>
              <option value="de" ${state.briefLanguage === 'de' ? 'selected' : ''}>German (de)</option>
            </select>
          </label>
        </div>

        <label class="form-label" for="cbTopicInput">
          Creative Topic / Brief Anchor
          <input type="text" id="cbTopicInput" name="topic" required minlength="2" maxlength="280" value="${e(state.activeBrief?.topic || '')}" placeholder="e.g. 3 warning signs before waterproofing an exterior wall" />
        </label>

        <div>
          <span class="intel-hint">Select Caption Approach (generates tailored brief + all 7 caption styles):</span>
          <div class="intel-tablist" role="tablist" aria-label="Caption approach styles">
            ${INTEL_CAPTION_STYLES.map(([key, label]) => `
              <button type="button" role="tab" class="intel-tab" aria-selected="${(state.selectedCaptionStyle || 'educational') === key ? 'true' : 'false'}" data-action="switch-caption-style" data-style="${key}">
                ${e(label)}
              </button>
            `).join('')}
          </div>
          <input type="hidden" name="caption_style" value="${e(state.selectedCaptionStyle || 'educational')}" />
        </div>

        <label class="form-label" for="cbFactsInput">
          Verified Facts to Ground Copy (Optional, one per line)
          <textarea id="cbFactsInput" name="verified_facts" rows="2" placeholder="Optional verified numbers, schedules, or specifications..."></textarea>
        </label>

        <div style="display:flex; gap:10px; flex-wrap:wrap;">
          <button type="submit" class="btn btn-primary">${icon('sparkles')} Generate Creative Brief &amp; Captions</button>
        </div>
      </form>

      ${state.activeBrief ? `
        <div style="margin-top:20px; padding-top:18px; border-top:1px solid var(--border-subtle);">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
            <div>
              <div class="eyebrow">${e(state.activeBrief.brand_name)} · ${e(String(state.activeBrief.format_type || '').toUpperCase())} BRIEF</div>
              <h3 style="margin:2px 0;">${e(state.activeBrief.topic)}</h3>
            </div>
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
              <span class="tag">${e(state.activeBrief.language?.toUpperCase() || 'EN')}</span>
              <span class="tag">${e(state.activeBrief.caption_style)}</span>
              <button type="button" class="btn btn-sm btn-primary" data-action="save-brief-draft">${icon('check')} Save as Versioned Draft (Review Queue)</button>
            </div>
          </div>

          <div class="intel-grid-2">
            <div class="panel panel-pad" style="background:var(--bg-surface-elevated);">
              <div class="eyebrow">CONCEPT, HOOK &amp; VISUAL DIRECTION</div>
              <p style="margin:6px 0;"><b>Concept:</b> ${e(state.activeBrief.concept)}</p>
              <p style="margin:6px 0;"><b>Hook:</b> ${e(state.activeBrief.hook)}</p>
              <p style="margin:6px 0;"><b>Visual Direction:</b> ${e(state.activeBrief.visual_direction)}</p>
              <p style="margin:6px 0;"><b>Cover Guidance:</b> ${e(state.activeBrief.cover_design_guidance)}</p>
              <p style="margin:6px 0;"><b>CTA:</b> ${e(state.activeBrief.cta)}</p>
              <div style="margin-top:8px;">
                <span class="muted" style="font-size:12px;">On-Screen Overlays:</span>
                <div style="display:flex; flex-wrap:wrap; gap:6px; margin-top:4px;">
                  ${(state.activeBrief.on_screen_text || []).map(t => `<span class="tag">${e(t)}</span>`).join('')}
                </div>
              </div>
            </div>

            <div class="panel panel-pad" style="background:var(--bg-surface-elevated);">
              <div class="eyebrow">SCENE / SLIDE BREAKDOWN</div>
              <div style="display:grid; gap:8px; margin-top:8px;">
                ${(state.activeBrief.scene_breakdown || []).map(sc => `
                  <div class="intel-scene-row">
                    <b>${e(sc.step)}</b>
                    <div class="muted" style="font-size:12.5px;"><b>Visual:</b> ${e(sc.visual)}</div>
                    <div class="muted" style="font-size:12.5px;"><b>Copy/Audio:</b> ${e(sc.audio_or_copy)}</div>
                    <div style="font-size:12px; color:var(--primary-accent);">On-screen: "${e(sc.on_screen_text)}"</div>
                  </div>
                `).join('')}
              </div>
            </div>
          </div>

          <div class="panel panel-pad" style="margin-top:14px; background:var(--bg-surface-elevated);">
            <div class="eyebrow">ACTIVE CAPTION &amp; FOCUSED HASHTAGS</div>
            <pre style="white-space:pre-wrap; font-family:inherit; margin:8px 0; line-height:1.5;">${e(state.activeBrief.caption)}</pre>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              ${(state.activeBrief.hashtags || []).map(h => `<span class="tag">${e(h)}</span>`).join('')}
            </div>
          </div>

          ${state.activeCaptions?.variants?.length ? `
            <div style="margin-top:14px;">
              <div class="eyebrow" style="margin-bottom:8px;">ALL GENERATED CAPTION APPROACHES (CLICK TO APPLY TO BRIEF)</div>
              <div class="media-card-grid">
                ${state.activeCaptions.variants.map((v, i) => `
                  <article class="media-card" style="padding:12px; display:flex; flex-direction:column; gap:6px;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                      <span class="tag good">${e(v.style)}</span>
                      <span class="muted" style="font-size:11px;">${e(v.language)}</span>
                    </div>
                    <p style="font-size:13px; margin:4px 0; white-space:pre-wrap; flex:1;">${e(v.caption)}</p>
                    <button type="button" class="btn btn-sm btn-subtle" data-action="use-brief-variant" data-index="${i}">Use This Caption</button>
                  </article>
                `).join('')}
              </div>
            </div>
          ` : ''}
        </div>
      ` : ''}
    </section>

    <!-- AI Image Studio (Text-to-Image for Social Channels) -->
    <div class="section-heading" style="display:flex; justify-content:space-between; align-items:center; margin-top:24px;">
      <div>
        <h2>AI Image Studio</h2>
        <p>Generate platform-sized brand visuals from a prompt (Gemini Imagen / free Pollinations fallback) and send straight to Review Queue</p>
      </div>
      <span class="tag good">${icon('sparkles')} Zero Extra Video Cost</span>
    </div>

    <div class="intel-grid-2" style="margin-top:12px;">
      <section class="panel panel-pad">
        <div class="eyebrow">TEXT-TO-IMAGE GENERATOR</div>
        <form id="aiImageGenerateForm" class="form-stack" style="margin-top:10px;">
          <div class="intel-grid-2">
            <label class="form-label">Brand
              <select name="brand_id">
                ${getKnownBrands().map(b => {
                  const { brand } = getBrandProfileFields(b);
                  return `<option value="${e(brand.id)}" ${state.intelBrand === brand.id || state.intelBrand === b ? 'selected' : ''}>${e(brand.name)}</option>`;
                }).join('')}
              </select>
            </label>
            <label class="form-label">Visual Style
              <select name="style">
                <option value="editorial">Editorial Brand Photo</option>
                <option value="photorealistic">Photorealistic Commercial</option>
                <option value="minimal_product">Minimalist Product</option>
                <option value="illustration">Modern Illustration</option>
                <option value="cinematic">Cinematic 35mm</option>
              </select>
            </label>
          </div>
          <label class="form-label">Image Prompt
            <textarea id="aiImagePromptInput" name="prompt" rows="3" required minlength="3" maxlength="1000" placeholder="e.g. Modern minimalist architectural concrete facade at golden hour, warm editorial sunlight, clean composition...">${e(state.aiImagePrompt || '')}</textarea>
          </label>
          <div class="intel-grid-2">
            <label class="form-label">Platform Size Preset
              <select name="preset">
                <option value="instagram_portrait">Instagram Portrait (1080x1350)</option>
                <option value="instagram_square">Instagram Square (1080x1080)</option>
                <option value="instagram_story">Instagram Story / Cover (1080x1920)</option>
                <option value="facebook_feed">Facebook Feed (1200x630)</option>
                <option value="linkedin_post">LinkedIn Post (1200x627)</option>
                <option value="youtube_thumbnail">YouTube Thumbnail (1280x720)</option>
              </select>
            </label>
            <label class="form-label">AI Provider
              <select name="provider">
                <option value="auto">Auto (Gemini -> Free Pollinations)</option>
                <option value="gemini">Gemini Imagen</option>
                <option value="pollinations">Pollinations (Free)</option>
              </select>
            </label>
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button type="submit" id="aiImageGenerateBtn" class="btn btn-primary btn-sm">${icon('sparkles')} Generate Image</button>
            ${state.activeBrief ? `<button type="button" class="btn btn-subtle btn-sm" data-action="use-brief-for-image">Use Brief Visual Direction</button>` : ''}
          </div>
        </form>
      </section>

      <section class="panel panel-pad" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <div class="eyebrow">GENERATED IMAGE PREVIEW</div>
            ${state.generatedImage ? `<span class="tag good">${e(state.generatedImage.provider || 'ai')} · ${e(state.generatedImage.dimensions || '')}</span>` : ''}
          </div>
          ${state.generatedImage?.asset?.preview_url ? `
            <div style="margin-top:10px; border-radius:10px; overflow:hidden; border:1px solid var(--border-subtle); background:#0b1220; max-height:300px; display:flex; align-items:center; justify-content:center;">
              <img src="${e(state.generatedImage.asset.preview_url)}" alt="AI generated image" style="max-width:100%; max-height:300px; object-fit:contain;" />
            </div>
            <div class="muted" style="font-size:12px; margin-top:8px; font-family:var(--font-mono);">Asset ID: ${e(state.generatedImage.asset.id)}</div>
          ` : `
            <div style="margin-top:14px; padding:42px 18px; text-align:center; border:1px dashed var(--border-subtle); border-radius:10px; color:var(--text-muted);">
              ${icon('image')}
              <div style="margin-top:8px; font-size:13.5px;">Your generated image will appear here, automatically sized for your target social platform and saved to Media Library.</div>
            </div>
          `}
        </div>
        ${state.generatedImage?.asset?.id ? `
          <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:12px;">
            <button type="button" class="btn btn-primary btn-sm" data-action="send-generated-image-review">${icon('check')} Send to Review Queue</button>
          </div>
        ` : ''}
      </section>
    </div>

    <!-- Free FFmpeg Image-to-Reel Generator -->
    <div class="section-heading" style="display:flex; justify-content:space-between; align-items:center; margin-top:24px;">
      <div>
        <h2>Image-to-Reel Maker (FFmpeg)</h2>
        <p>Convert any AI Image Studio output or uploaded photo into a 9:16 vertical MP4 Reel / YouTube Short at \$0 video API cost</p>
      </div>
      <span class="tag good">${icon('video')} 9:16 Vertical MP4</span>
    </div>

    <div class="intel-grid-2" style="margin-top:12px;">
      <section class="panel panel-pad">
        <div class="eyebrow">MOTION &amp; HOOK OVERLAY</div>
        <form id="imageToReelForm" class="form-stack" style="margin-top:10px;">
          <div class="intel-grid-2">
            <label class="form-label">Source Image Asset ID
              <input type="text" id="reelSourceAssetId" name="media_asset_id" required value="${e(state.generatedImage?.asset?.id || '')}" placeholder="e.g. ast_... (auto-filled from AI Image)" />
            </label>
            <label class="form-label">Motion Preset
              <select name="motion">
                <option value="zoom_in">Slow Zoom In</option>
                <option value="zoom_out">Slow Zoom Out</option>
                <option value="pan_up">Vertical Pan Up</option>
                <option value="static">Static Card</option>
              </select>
            </label>
          </div>
          <label class="form-label">Hook Text Overlay (Top Card, Optional)
            <input type="text" name="hook_text" maxlength="140" value="${e(state.activeBrief?.hook || '')}" placeholder="e.g. 3 waterproofing checks before monsoon..." />
          </label>
          <div class="intel-grid-2">
            <label class="form-label">CTA Footer (Optional)
              <input type="text" name="cta_text" maxlength="100" value="${e(state.activeBrief?.cta || '')}" placeholder="e.g. Save this checklist" />
            </label>
            <label class="form-label">Duration (Seconds)
              <input type="number" name="duration_seconds" min="3" max="30" value="6" />
            </label>
          </div>
          <button type="submit" id="imageToReelBtn" class="btn btn-primary btn-sm">${icon('video')} Render 9:16 Reel (MP4)</button>
        </form>
      </section>

      <section class="panel panel-pad" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <div class="eyebrow">RENDERED REEL PREVIEW</div>
            ${state.generatedReel ? `<span class="tag good">${e(state.generatedReel.dimensions || '1080x1920')} · ${e(String(state.generatedReel.duration_seconds || 6))}s</span>` : ''}
          </div>
          ${state.generatedReel?.asset?.preview_url ? `
            <div style="margin-top:10px; border-radius:10px; overflow:hidden; border:1px solid var(--border-subtle); background:#0b1220; max-height:300px; display:flex; align-items:center; justify-content:center;">
              <video src="${e(state.generatedReel.asset.preview_url)}" controls muted playsinline style="max-width:100%; max-height:300px;"></video>
            </div>
            <div class="muted" style="font-size:12px; margin-top:8px; font-family:var(--font-mono);">Asset ID: ${e(state.generatedReel.asset.id)}</div>
          ` : `
            <div style="margin-top:14px; padding:42px 18px; text-align:center; border:1px dashed var(--border-subtle); border-radius:10px; color:var(--text-muted);">
              ${icon('video')}
              <div style="margin-top:8px; font-size:13.5px;">Generate an AI image above (or paste any Asset ID) and render a 9:16 MP4 Reel ready for Instagram &amp; YouTube Shorts.</div>
            </div>
          `}
        </div>
        ${state.generatedReel?.asset?.id ? `
          <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:12px;">
            <button type="button" class="btn btn-primary btn-sm" data-action="send-generated-reel-review">${icon('check')} Send Reel to Review Queue</button>
          </div>
        ` : ''}
      </section>
    </div>

    <!-- Pillow Platform Asset Resize, Carousel Slides & Thumbnail Studio -->
    <div class="section-heading" style="display:flex; justify-content:space-between; align-items:center; margin-top:24px;">
      <div>
        <h2>Visual Asset Studio &amp; Platform Dimensions</h2>
        <p>Render brand-safe Carousel slides, YouTube/Reels thumbnails, and resize uploaded assets cleanly via Pillow</p>
      </div>
      <span class="tag ${env.rendererConfigured ? 'good' : 'warn'}">
        ${env.rendererConfigured ? 'Video Renderer Connected' : 'Video AI Renderer: Unconfigured (Image Lab Active)'}
      </span>
    </div>

    <div class="intel-grid-2" style="margin-top:12px;">
      <section class="panel panel-pad">
        <div class="eyebrow">THUMBNAIL &amp; CAROUSEL SLIDE GENERATOR</div>
        <form id="creativeSlidesForm" class="form-stack" style="margin-top:10px;">
          <label class="form-label">Brand
            <select name="brand_id">
              ${getKnownBrands().map(b => {
                const { brand } = getBrandProfileFields(b);
                return `<option value="${e(brand.id)}">${e(brand.name)}</option>`;
              }).join('')}
            </select>
          </label>
          <label class="form-label">Headline / Title
            <input type="text" name="title" required maxlength="140" placeholder="e.g. 5 Foundation Checks Before Pouring Concrete" />
          </label>
          <label class="form-label">Carousel Slide Points (one per line, 2–10 slides; leave 1 line for 1280x720 Thumbnail)
            <textarea name="slides_text" rows="3" placeholder="Slide 1: Verify curing water quality&#10;Slide 2: Check rebar spacing and cover"></textarea>
          </label>
          <label class="form-label">Dimension Preset
            <select name="preset">
              <option value="instagram_portrait">Instagram Portrait (1080x1350)</option>
              <option value="instagram_square">Instagram Square (1080x1080)</option>
              <option value="linkedin_post">LinkedIn Feed (1200x627)</option>
            </select>
          </label>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button type="submit" class="btn btn-primary btn-sm">${icon('image')} Render Slides / Thumbnail Asset</button>
          </div>
        </form>
      </section>

      <section class="panel panel-pad">
        <div class="eyebrow">ASSET RESIZE FOR SOCIAL CHANNELS</div>
        <form id="creativeResizeForm" class="form-stack" style="margin-top:10px;">
          <label class="form-label">Source Media Asset ID (from uploads)
            <input type="text" name="media_asset_id" required placeholder="e.g. ast_..." />
          </label>
          <label class="form-label">Target Platform Dimension Preset
            <select name="preset">
              <option value="instagram_portrait">Instagram Portrait (1080x1350)</option>
              <option value="instagram_square">Instagram Square (1080x1080)</option>
              <option value="instagram_story">Instagram / Reels Story (1080x1920)</option>
              <option value="facebook_feed">Facebook Pages Feed (1200x630)</option>
              <option value="linkedin_post">LinkedIn Post (1200x627)</option>
              <option value="youtube_thumbnail">YouTube Thumbnail (1280x720)</option>
            </select>
          </label>
          <label class="form-label">Optional Caption Banner Overlay
            <input type="text" name="headline_overlay" maxlength="120" placeholder="Optional bottom bar text..." />
          </label>
          <button type="submit" class="btn btn-subtle btn-sm">${icon('sliders')} Resize &amp; Save Asset</button>
        </form>
      </section>
    </div>

    <!-- Real Renderer Activity Table -->
    <div class="section-heading" style="margin-top:32px; display:flex; justify-content:space-between; align-items:center;">
      <div>
        <h2>Production Job Tracking</h2>
        <p>Authoritative creative rendering jobs and their Social Studio import status ${isDemo() ? '· sample' : ''}</p>
      </div>
      <button class="btn btn-sm btn-subtle" data-action="refresh">${icon('refresh')} Refresh Status</button>
    </div>

    <div class="panel panel-pad" style="margin-top:14px;">
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Editorial Slot / Job</th>
              <th>Brand / Channel</th>
              <th>Status</th>
              <th>Rendered Date</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${jobs.length ? jobs.map(p => {
              const slot = state.plans.flatMap(p => p.slots || []).find(s => s.id === p.slot_id);
              return `
                <tr>
                  <td>
                    <b class="table-primary">${e(trunc(slot?.topic || p.generation_id, 48))}</b><br />
                    <span class="muted" style="font-family:var(--font-mono); font-size:12.5px;">${e(trunc(p.generation_id, 32))}</span>
                  </td>
                  <td>
                    ${e(brandName(p.brand))}<br />
                    <span class="muted">${e(p.platform)}</span>
                  </td>
                  <td>${tag(p.status)}</td>
                  <td>${e(dateLabel(p.created_at))}</td>
                  <td>
                    ${p.content_id ? `
                      <button class="btn-link" data-action="open-review" data-id="${e(p.content_id)}">Open Draft ↗</button>
                      <button class="btn-link" data-action="caption-ideas" data-id="${e(p.id)}">Caption Ideas</button>
                    ` : p.status === 'uncertain' ? `
                      <span class="tag danger">Reconciliation Needed</span>
                    ` : '<span class="muted">Awaiting Import</span>'}
                  </td>
                </tr>
              `;
            }).join('') : `
              <tr>
                <td colspan="5" style="text-align:center; padding:32px; color:var(--text-muted);">
                  No production jobs found. Select an editorial slot in Content Planner to begin.
                </td>
              </tr>
            `}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

// --------------------------------------------------------------------------
// 12. SCREEN 5: REVIEW QUEUE (HUMAN-IN-THE-LOOP APPROVAL GATE)
// --------------------------------------------------------------------------
function renderReviews() {
  const drafts = state.content.filter(c => c.status === 'draft').length;
  const changesReq = state.content.filter(c => c.status === 'changes_requested').length;
  const approved = state.content.filter(c => c.status === 'approved').length;
  const tab = state.reviewTab || 'draft';
  const catFilter = state.reviewCategoryFilter || 'all';
  const items = state.content
    .filter(c => tab === 'all' || c.status === tab)
    .filter(c => state.brandFilter === 'all' || state.brandFilter === c.brand)
    .filter(c => catFilter === 'all' || (c.category || 'campaign_creative') === catFilter)
    .sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

  return pageHead(
    'HUMAN-IN-THE-LOOP APPROVAL',
    'Review with intention.',
    'No content may reach Meta channels without explicit human verification of facts, visuals, and copy.',
    `
      <button class="btn btn-subtle" data-action="navigate" data-target="saas">${icon('link')} Client Review Portal</button>
      <button class="btn btn-subtle" data-action="upload-draft">${icon('upload')} Upload Draft Asset</button>
      <button class="btn btn-primary" data-action="navigate" data-target="planner">${icon('sparkles')} Request New Creative</button>
    `
  ) + `
    <div class="panel panel-pad">
      <!-- Tabs & Brand Filtering -->
      <div style="display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:16px;">
        <div class="tabs" style="margin-bottom:0; border:none; padding-bottom:0;">
          <button class="tab-btn ${tab === 'draft' ? 'active' : ''}" data-action="review-tab" data-tab="draft">
            Waiting for Approval <span class="tab-count">${drafts}</span>
          </button>
          <button class="tab-btn ${tab === 'changes_requested' ? 'active' : ''}" data-action="review-tab" data-tab="changes_requested">
            Changes Requested <span class="tab-count">${changesReq}</span>
          </button>
          <button class="tab-btn ${tab === 'approved' ? 'active' : ''}" data-action="review-tab" data-tab="approved">
            Approved <span class="tab-count">${approved}</span>
          </button>
          <button class="tab-btn ${tab === 'all' ? 'active' : ''}" data-action="review-tab" data-tab="all">
            All Creatives
          </button>
        </div>

        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <select class="select" id="reviewCategoryFilter" aria-label="Filter review queue by category">
            <option value="all" ${catFilter === 'all' ? 'selected' : ''}>All Categories</option>
            <option value="educational" ${catFilter === 'educational' ? 'selected' : ''}>Educational</option>
            <option value="promotional" ${catFilter === 'promotional' ? 'selected' : ''}>Promotional</option>
            <option value="product_announcement" ${catFilter === 'product_announcement' ? 'selected' : ''}>Product Announcement</option>
            <option value="campaign_creative" ${catFilter === 'campaign_creative' ? 'selected' : ''}>Campaign Creative</option>
          </select>
          <select class="select" id="reviewBrandFilter" aria-label="Filter review queue by brand">
          <option value="all">All Brands</option>
          ${[...new Set(state.accounts.map(a => a.brand))].map(b => `
            <option value="${e(b)}" ${state.brandFilter === b ? 'selected' : ''}>${e(brandName(b))}</option>
          `).join('')}
        </select>
        </div>
      </div>

      <!-- Creatives List -->
      <div class="review-list">
        ${items.length ? items.map(c => {
          const image = previewUrl(c);
          return `
            <div class="review-row">
              <div class="review-preview">
                ${image ? `
                  <img src="${e(image)}" alt="Draft visual preview" loading="lazy" />
                ` : `
                  <div class="faux-preview green" style="padding:10px;">
                    <span class="faux-brand" style="font-size:7px;">YUJ</span>
                    <b style="font-family:var(--font-serif); font-size:11px;">${e(brandName(c.brand))}</b>
                    <span class="faux-bottom" style="font-size:7px;">DRAFT ASSET</span>
                  </div>
                `}
              </div>
              <div class="review-body">
                <h3>${e(trunc(c.caption, 110))}</h3>
                <p>${e(brandName(c.brand))} · ${e(c.content_type || 'image')} · <span class="tag">${e(String(c.category || 'campaign_creative').replaceAll('_', ' '))}</span> · ${e(campaignName(c.campaign_id))} · <span class="tag">v${e(c.current_version || 1)}</span> ${c.creative_brief ? '<span class="tag good">Brief Attached</span>' : ''}</p>
                <small>Created ${dateLabel(c.created_at)} · ${c.rejection_reason ? `Feedback: ${e(c.rejection_reason)}` : (c.status === 'draft' ? 'Pending human approval' : c.status === 'approved' ? 'Verified & Approved' : e(c.status))}</small>
              </div>
              <div class="review-actions">
                ${state.contentScores?.[c.id] ? `<span class="tag ${state.contentScores[c.id].readiness_level === 'strong' ? 'good' : 'warn'}">Quality ${e(state.contentScores[c.id].overall_score)}/100</span>` : ''}
                ${tag(c.status)}
                <button class="btn btn-sm btn-subtle" data-action="duplicate-content" data-id="${e(c.id)}">Duplicate</button>
                <button class="btn btn-sm btn-subtle" data-action="score-content" data-id="${e(c.id)}">
                  ${icon('shield')} Audit Quality
                </button>
                <button class="btn btn-sm btn-subtle" data-action="open-review" data-id="${e(c.id)}">
                  ${icon('eye')} View & Edit
                </button>
                ${(c.status === 'draft' || c.status === 'changes_requested') ? `
                  <button class="btn btn-sm btn-subtle" data-action="request-changes" data-id="${e(c.id)}">Request Changes</button>
                  <button class="btn btn-sm btn-primary" data-action="approve" data-id="${e(c.id)}">
                    ${icon('check')} Approve Creative
                  </button>
                ` : c.status === 'approved' ? `
                  <button class="btn btn-sm btn-soft" data-action="schedule" data-id="${e(c.id)}">
                    ${icon('calendar')} Schedule Post
                  </button>
                ` : ''}
              </div>
            </div>
          `;
        }).join('') : empty('Review queue is completely clear', 'No creatives match this filter. Generate from Content Planner or upload a manual draft.')}
      </div>
    </div>

    <!-- Governance Invariant Notice -->
    <div class="notice info" style="margin-top:24px;">
      ${icon('shield')}
      <div>
        <b>Security Invariant:</b> Reviewing is never publishing. Approval certifies that visual layout, factual claims, and brand assets comply with governance before scheduling is unlocked.
      </div>
    </div>
  `;
}

// --------------------------------------------------------------------------
// 13. SCREEN 6: PUBLISHING CALENDAR (REFERENCE IMAGE 1 INSPIRATION)
// --------------------------------------------------------------------------
function renderCalendar() {
  const currentMonth = state.calendarMonth || new Date(new Date().getFullYear(), new Date().getMonth(), 1);
  const selectedDate = state.calendarSelectedDate || new Date();
  const selectedBrand = state.brandFilter || 'all';
  const selectedPlatform = state.calendarPlatformFilter || 'all';
  const selectedStatus = state.calendarStatusFilter || 'all';
  const viewMode = state.calendarViewMode || 'month';

  const source = state.calendarEntries || state.jobs;
  
  // Filter jobs based on selected criteria
  const filteredJobs = source.filter(j => {
    const jobBrand = j.brand || state.content.find(c => c.id === j.content_id)?.brand;
    const matchBrand = selectedBrand === 'all' || jobBrand === selectedBrand;
    const matchPlatform = selectedPlatform === 'all' || j.platform === selectedPlatform;
    const matchStatus = selectedStatus === 'all' || j.status === selectedStatus;
    return matchBrand && matchPlatform && matchStatus;
  });

  const monthYearLabel = currentMonth.toLocaleDateString('en-IN', { month: 'long', year: 'numeric' });
  const selectedDayStr = selectedDate.toDateString();
  const dayJobs = filteredJobs.filter(j => new Date(j.run_at).toDateString() === selectedDayStr)
    .sort((a, b) => new Date(a.run_at) - new Date(b.run_at));

  // Build the center calendar view
  let calendarCenterHtml = '';

  if (viewMode === 'month') {
    // 7-column monthly grid
    const year = currentMonth.getFullYear();
    const month = currentMonth.getMonth();
    const firstDayIndex = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const daysInPrevMonth = new Date(year, month, 0).getDate();

    const weekdayHeaders = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
    let gridCellsHtml = weekdayHeaders.map(day => `
      <div class="cal-weekday-header">${day}</div>
    `).join('');

    // Days from previous month
    for (let i = firstDayIndex - 1; i >= 0; i--) {
      const dayNum = daysInPrevMonth - i;
      const cellDate = new Date(year, month - 1, dayNum);
      const isSelected = cellDate.toDateString() === selectedDayStr;
      const cellJobs = filteredJobs.filter(j => new Date(j.run_at).toDateString() === cellDate.toDateString());
      gridCellsHtml += renderCalCell(cellDate, dayNum, true, false, isSelected, cellJobs);
    }

    // Days in current month
    const todayStr = new Date().toDateString();
    for (let dayNum = 1; dayNum <= daysInMonth; dayNum++) {
      const cellDate = new Date(year, month, dayNum);
      const isToday = cellDate.toDateString() === todayStr;
      const isSelected = cellDate.toDateString() === selectedDayStr;
      const cellJobs = filteredJobs.filter(j => new Date(j.run_at).toDateString() === cellDate.toDateString());
      gridCellsHtml += renderCalCell(cellDate, dayNum, false, isToday, isSelected, cellJobs);
    }

    // Days from next month
    const totalRendered = firstDayIndex + daysInMonth;
    const nextDaysCount = (7 - (totalRendered % 7)) % 7;
    for (let dayNum = 1; dayNum <= nextDaysCount; dayNum++) {
      const cellDate = new Date(year, month + 1, dayNum);
      const isSelected = cellDate.toDateString() === selectedDayStr;
      const cellJobs = filteredJobs.filter(j => new Date(j.run_at).toDateString() === cellDate.toDateString());
      gridCellsHtml += renderCalCell(cellDate, dayNum, true, false, isSelected, cellJobs);
    }

    calendarCenterHtml = `<div class="month-grid">${gridCellsHtml}</div>`;
  } else if (viewMode === 'day') {
    const tzName = Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Kolkata';
    calendarCenterHtml = `
      <div class="panel panel-pad" style="min-height:380px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
          <div>
            <div class="eyebrow">DAILY TIMELINE · ${e(tzName)}</div>
            <h3 style="margin:2px 0;">${e(selectedDate.toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }))}</h3>
          </div>
          <span class="pill">${dayJobs.length} scheduled</span>
        </div>
        ${dayJobs.length ? `
          <div style="display:grid; gap:10px;">
            ${dayJobs.map(j => {
              const c = state.content.find(x => x.id === j.content_id);
              const caption = j.caption_preview || c?.caption || 'Social Dispatch';
              const approvalBadge = c ? tag(c.status) : '';
              return `
                <div class="setting-row" style="cursor:pointer;" draggable="true" data-job-id="${e(j.id)}" data-action="calendar-job" data-id="${e(j.id)}">
                  <div>
                    <strong>${e(timeLabel(j.run_at))} · ${e(String(j.platform || 'instagram').toUpperCase())}</strong>
                    <small>${e(trunc(caption, 96))} · ${e(accountName(j.account_id))}</small>
                  </div>
                  <div style="display:flex; gap:6px; align-items:center;">
                    ${approvalBadge}
                    ${tag(j.status)}
                  </div>
                </div>
              `;
            }).join('')}
          </div>
        ` : empty('No dispatches on this day', 'Drag a post onto another date or use Bulk Schedule / Schedule Post to populate this day.')}
      </div>
    `;
  } else {
    // Week Mode
    const from = state.calendarStart || startWeek(new Date());
    const weekDays = Array.from({ length: 7 }, (_, i) => {
      const day = addDays(from, i);
      const isToday = day.toDateString() === new Date().toDateString();
      const isSelected = day.toDateString() === selectedDayStr;
      const dayJobsInWeek = filteredJobs.filter(j => new Date(j.run_at).toDateString() === day.toDateString());
      return `
        <div class="calendar-cell ${isToday ? 'today' : ''} ${isSelected ? 'selected-day' : ''}" data-action="calendar-select-date" data-date="${day.toISOString()}" data-drop-date="${day.toISOString()}">
          <div class="calendar-top">
            ${day.toLocaleDateString('en-IN', { weekday: 'short' })}
            <b>${day.getDate()}</b>
          </div>
          ${dayJobsInWeek.length ? dayJobsInWeek.map(j => {
            const pTag = j.platform === 'instagram' ? 'IG' : j.platform === 'facebook' ? 'FB' : j.platform === 'linkedin' ? 'LI' : j.platform === 'youtube' ? 'YT' : String(j.platform || 'IG').slice(0, 2).toUpperCase();
            return `
              <button class="calendar-post ${j.status === 'published' ? 'gray' : j.status === 'scheduled' ? '' : 'orange'}" draggable="true" data-job-id="${e(j.id)}" data-action="calendar-job" data-id="${e(j.id)}" title="${e(accountName(j.account_id))} · ${e(j.status)}">
                ${e(pTag)} · ${e(trunc(j.caption_preview || state.content.find(c => c.id === j.content_id)?.caption || j.status, 24))}
              </button>
            `;
          }).join('') : '<span class="week-empty">No posts</span>'}
        </div>
      `;
    }).join('');
    calendarCenterHtml = `<div class="mini-calendar">${weekDays}</div>`;
  }

  const selectedDateFormatted = selectedDate.toLocaleDateString('en-IN', {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  });

  return pageHead(
    'PUBLISHING CALENDAR',
    'Editorial orchestration & dispatch timing.',
    'Interactive monthly, weekly & daily schedule, drag-and-drop rescheduling, conflict checks, and multi-platform receipts.',
    `
      <button class="btn btn-subtle" data-action="open-bulk-schedule">${icon('calendar')} Bulk Schedule</button>
      <button class="btn btn-primary" data-action="navigate" data-target="reviews">
        ${icon('plus')} Schedule Approved Post
      </button>
    `
  ) + `
    <!-- 3-Part Calendar Workspace (Inspired by Reference Image 1) -->
    <div class="calendar-workspace">
      <!-- Main Calendar Grid Area (70-75% Width) -->
      <div class="calendar-main">
        <!-- Controls & Navigation Toolbar -->
        <div class="cal-toolbar">
          <div class="cal-nav-group">
            <button class="icon-btn" data-action="calendar-month-prev" aria-label="Previous month">${icon('back')}</button>
            <h2 class="cal-month-title">${e(monthYearLabel)}</h2>
            <button class="icon-btn" data-action="calendar-month-next" aria-label="Next month">${icon('arrow')}</button>
            <button class="btn btn-sm btn-subtle" data-action="calendar-month-today">Today</button>
          </div>

          <!-- View Switcher (Month / Week / Day) -->
          <div class="cal-view-switch">
            <button type="button" class="cal-view-btn ${viewMode === 'month' ? 'active' : ''}" data-action="calendar-view-mode" data-mode="month">
              ${icon('calendarView')} Month
            </button>
            <button type="button" class="cal-view-btn ${viewMode === 'week' ? 'active' : ''}" data-action="calendar-view-mode" data-mode="week">
              ${icon('listView')} Week
            </button>
            <button type="button" class="cal-view-btn ${viewMode === 'day' ? 'active' : ''}" data-action="calendar-view-mode" data-mode="day">
              ${icon('clock')} Day
            </button>
          </div>

          <!-- Filters -->
          <div class="cal-filters-group">
            <select class="select" id="calendarBrandFilter" style="min-width:140px;">
              <option value="all">All Brands</option>
              ${[...new Set(state.accounts.map(a => a.brand))].map(b => `
                <option value="${e(b)}" ${selectedBrand === b ? 'selected' : ''}>${e(brandName(b))}</option>
              `).join('')}
            </select>

            <select class="select" id="calendarPlatformFilter" style="min-width:130px;">
              <option value="all" ${selectedPlatform === 'all' ? 'selected' : ''}>All Platforms</option>
              <option value="instagram" ${selectedPlatform === 'instagram' ? 'selected' : ''}>Instagram</option>
              <option value="facebook" ${selectedPlatform === 'facebook' ? 'selected' : ''}>Facebook</option>
              <option value="linkedin" ${selectedPlatform === 'linkedin' ? 'selected' : ''}>LinkedIn</option>
              <option value="youtube" ${selectedPlatform === 'youtube' ? 'selected' : ''}>YouTube</option>
            </select>

            <select class="select" id="calendarStatusFilter" style="min-width:120px;">
              <option value="all" ${selectedStatus === 'all' ? 'selected' : ''}>All Statuses</option>
              <option value="scheduled" ${selectedStatus === 'scheduled' ? 'selected' : ''}>Scheduled</option>
              <option value="published" ${selectedStatus === 'published' ? 'selected' : ''}>Published</option>
              <option value="held" ${selectedStatus === 'held' ? 'selected' : ''}>Held</option>
              <option value="failed" ${selectedStatus === 'failed' ? 'selected' : ''}>Failed</option>
            </select>
          </div>
        </div>

        <!-- Rendered Grid -->
        ${calendarCenterHtml}

        <div class="form-help" style="margin-top:16px;">
          ${filteredJobs.length} dispatch(es) matching current filters. Click any day on the grid to inspect scheduled times, or click an event chip to view full publication details.
        </div>
      </div>

      <!-- Right-Side Contextual Daily Schedule Inspector (25-30% Width) -->
      <div class="calendar-sidebar">
        <div class="daily-schedule-head">
          <div>
            <div class="daily-schedule-title">Daily Schedule</div>
            <h3 class="daily-schedule-date">${e(selectedDateFormatted)}</h3>
          </div>
          <span class="pill">${dayJobs.length} dispatch${dayJobs.length === 1 ? '' : 'es'}</span>
        </div>

        <div class="daily-schedule-list">
          ${dayJobs.length ? dayJobs.map(j => {
            const c = state.content.find(x => x.id === j.content_id);
            const caption = j.caption_preview || c?.caption || 'Dispatched social publication';
            const timeStr = new Date(j.run_at).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', hour12: true });
            const pLabel = j.platform === 'instagram' ? 'Instagram' : j.platform === 'facebook' ? 'Facebook' : 'LinkedIn';
            const pIcon = j.platform === 'instagram' ? 'instagram' : j.platform === 'facebook' ? 'facebook' : 'linkedin';
            const thumb = previewUrl(c);

            return `
              <div class="daily-schedule-card">
                <div class="daily-card-top">
                  <span class="daily-card-time">${icon('clock')} ${e(timeStr)}</span>
                  ${tag(j.status)}
                </div>
                <h4 class="daily-card-title">${e(caption)}</h4>
                <div class="daily-card-meta">
                  <span>${icon(pIcon)} <b>${e(pLabel)}</b></span>
                  <span>·</span>
                  <span>${e(accountName(j.account_id))}</span>
                </div>
                ${j.remote_post_id ? `
                  <div class="daily-card-receipt">
                    ${icon('check')} Meta Receipt: ${e(j.remote_post_id)}
                  </div>
                ` : ''}
                <div class="daily-card-actions">
                  <button class="btn btn-sm btn-subtle" data-action="calendar-job" data-id="${e(j.id)}">
                    ${j.status === 'scheduled' ? 'Inspect / Reschedule' : 'View Details'} ↗
                  </button>
                </div>
              </div>
            `;
          }).join('') : `
            <div class="daily-schedule-empty">
              <div class="daily-empty-icon">${icon('calendar')}</div>
              <p style="font-weight:750; color:var(--text-primary); margin:0 0 6px;">No Dispatches Scheduled</p>
              <p style="font-size:13.5px; margin:0 0 16px;">There are no posts scheduled or published for ${e(selectedDateFormatted)}.</p>
              <button class="btn btn-sm btn-primary" data-action="navigate" data-target="reviews">
                ${icon('plus')} Schedule Approved Post
              </button>
            </div>
          `}
        </div>
      </div>
    </div>

    <!-- Upcoming Jobs List Table -->
    <div class="section-heading" style="margin-top:32px; display:flex; justify-content:space-between; align-items:center;">
      <div>
        <h2>All Scheduled Dispatches & Publication Receipts</h2>
        <p>Execution queue sorted by scheduled timestamp</p>
      </div>
      <span class="pill">${filteredJobs.length} item(s)</span>
    </div>

    <div class="panel panel-pad" style="margin-top:14px;">
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Post Preview / Account</th>
              <th>Scheduled Time (Asia/Kolkata)</th>
              <th>Channel</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            ${filteredJobs.length ? filteredJobs.slice().sort((a, b) => new Date(a.run_at) - new Date(b.run_at)).map(j => `
              <tr>
                <td>
                  <b class="table-primary">${e(trunc(j.caption_preview || state.content.find(c => c.id === j.content_id)?.caption || 'Social Post', 48))}</b><br />
                  <span class="muted">${e(accountName(j.account_id))}</span>
                </td>
                <td>${e(timeLabel(j.run_at))}</td>
                <td>
                  <span style="display:inline-flex; align-items:center; gap:5px;">
                    ${icon(j.platform === 'instagram' ? 'instagram' : j.platform === 'facebook' ? 'facebook' : 'linkedin')}
                    ${e(j.platform.toUpperCase())}
                  </span>
                </td>
                <td>${tag(j.status)}</td>
                <td>
                  <button class="btn-link" data-action="calendar-job" data-id="${e(j.id)}">Details ↗</button>
                </td>
              </tr>
            `).join('') : `
              <tr>
                <td colspan="5" style="text-align:center; padding:32px; color:var(--text-muted);">
                  No publishing jobs scheduled matching selected filters.
                </td>
              </tr>
            `}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function renderCalCell(cellDate, dayNum, isAdjacent, isToday, isSelected, cellJobs) {
  const dateISO = cellDate.toISOString();
  const maxChips = 3;
  const visibleChips = cellJobs.slice(0, maxChips);
  const remainingCount = cellJobs.length - maxChips;

  const chipsHtml = visibleChips.map(j => {
    const c = state.content.find(x => x.id === j.content_id);
    const caption = j.caption_preview || c?.caption || 'Dispatched post';
    const timeStr = new Date(j.run_at).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', hour12: true });
    const pTag = j.platform === 'instagram' ? 'IG' : j.platform === 'facebook' ? 'FB' : j.platform === 'linkedin' ? 'LI' : j.platform === 'youtube' ? 'YT' : String(j.platform || 'IG').slice(0, 2).toUpperCase();
    return `
      <button class="cal-event-chip chip-${j.status}" draggable="true" data-job-id="${e(j.id)}" data-action="calendar-job" data-id="${e(j.id)}" title="${e(timeStr)} · ${e(caption)} (${e(j.status)})">
        <span class="chip-platform-tag">${e(pTag)}</span>
        <span class="chip-caption">${e(trunc(caption, 16))}</span>
      </button>
    `;
  }).join('');

  const moreBtnHtml = remainingCount > 0 ? `
    <button class="cal-more-btn" data-action="calendar-select-date" data-date="${dateISO}">
      +${remainingCount} more
    </button>
  ` : '';

  return `
    <div class="cal-day-cell ${isAdjacent ? 'adjacent-month' : ''} ${isToday ? 'today' : ''} ${isSelected ? 'selected-day' : ''}" data-action="calendar-select-date" data-date="${dateISO}" data-drop-date="${dateISO}">
      <div class="cal-day-header">
        <span class="cal-day-num">${dayNum}</span>
        ${isToday ? '<span class="cal-today-badge">TODAY</span>' : ''}
      </div>
      <div class="cal-chips-container">
        ${chipsHtml}
        ${moreBtnHtml}
      </div>
    </div>
  `;
}

// --------------------------------------------------------------------------
// 14. SCREEN 7: PERFORMANCE INTELLIGENCE COMMAND CENTER (REFERENCE-ACCURATE)
// --------------------------------------------------------------------------
function renderAnalytics() {
  const analytics = getAggregatedAnalytics();
  const selectedCampaignObj = state.perfCampaign ? state.campaigns.find(c => c.id === state.perfCampaign) : null;
  const campaignTitle = selectedCampaignObj
    ? `${selectedCampaignObj.name.toUpperCase()} — CAMPAIGN PERFORMANCE`
    : 'PORTFOLIO PERFORMANCE INTELLIGENCE';
  const campaignSubtitle = selectedCampaignObj
    ? `Objective: ${selectedCampaignObj.objective.toUpperCase()} • Created by: ${selectedCampaignObj.created_by} • Verified Meta Telemetry`
    : `Aggregated Performance • Window: Last ${analytics.days} Days • Instagram Graph API / PostgreSQL Telemetry`;

  const perfGauge = (pct, color, label) => {
    const validPct = (typeof pct === 'number' && Number.isFinite(pct) && pct >= 0) ? Math.min(100, Math.round(pct)) : null;
    const r = 16;
    const circ = 2 * Math.PI * r;
    const offset = validPct !== null ? circ - (validPct / 100) * circ : circ;
    return `
      <div style="position:relative; width:38px; height:38px; display:grid; place-items:center; flex-shrink:0;">
        <svg viewBox="0 0 40 40" style="width:38px; height:38px; transform:rotate(-90deg);">
          <circle cx="20" cy="20" r="${r}" fill="none" stroke="#202834" stroke-width="3.5" />
          <circle cx="20" cy="20" r="${r}" fill="none" stroke="${validPct !== null ? color : '#364356'}" stroke-width="3.5"
            stroke-dasharray="${circ}" stroke-dashoffset="${offset}" stroke-linecap="round" />
        </svg>
        <span style="position:absolute; font-size:9px; font-weight:800; color:#F3F5F7;">${validPct !== null ? validPct + '%' : (label || '—')}</span>
      </div>
    `;
  };

  const perfIconBox = (ic, color) => `
    <div style="width:38px; height:38px; border-radius:50%; background:rgba(255,255,255,0.05); border:1px solid #293444; color:${color}; display:grid; place-items:center; flex-shrink:0;">
      ${icon(ic)}
    </div>
  `;

  const bestPlatformObj = [...analytics.platformBreakdown].sort((a, b) => b.reach - a.reach)[0];
  const bestPlatform = bestPlatformObj && bestPlatformObj.reach > 0
    ? `${bestPlatformObj.platform.toUpperCase()} (${formatNumber(bestPlatformObj.reach)} reach)`
    : 'None observed';

  return pageHead(
    'PERFORMANCE INTELLIGENCE',
    campaignTitle,
    campaignSubtitle,
    `
      <button class="btn btn-subtle" data-action="refresh-perf">${icon('refresh')} Sync Telemetry</button>
      <button class="perf-btn-export" data-action="export-report">${icon('upload')} Export Report</button>
    `
  ) + `
    <div class="perf-workspace">
      <!-- Top Header & Filter Controls Bar -->
      <div class="perf-top-bar">
        <div class="perf-top-title">
          <h2>${e(campaignTitle)}</h2>
          <p>${e(campaignSubtitle)}</p>
        </div>

        <div class="perf-top-controls">
          <button class="perf-select-btn" data-action="perf-date-picker">${icon('calendar')} Last ${analytics.days} Days ▾</button>
          <button class="perf-select-btn" data-action="perf-channel-filter">${analytics.platformFilter === 'all' ? 'All Channels' : analytics.platformFilter.toUpperCase()} ▾</button>
          <button class="perf-select-btn" data-action="perf-campaign-filter">${selectedCampaignObj ? e(selectedCampaignObj.name) : 'All Campaigns'} ▾</button>
          <button class="perf-btn-export" data-action="export-report">${icon('upload')} Export Report</button>
          <button class="icon-btn" data-action="refresh-perf" title="Sync Telemetry" style="background:#1B2330; border:1px solid #293444; border-radius:6px; color:#F3F5F7;">
            ${icon('refresh')}
          </button>
        </div>
      </div>

      <!-- Row of 7 KPI Cards (Dynamically Connected to Actual Backend Telemetry) -->
      <div class="perf-kpi-strip">
        <!-- 1. Total Impressions -->
        <div class="perf-kpi-card">
          <div class="perf-kpi-card-header">Total Impressions</div>
          <div class="perf-kpi-card-main">
            ${perfGauge(analytics.totalViews != null ? 100 : null, '#FF793D')}
            <div>
              <div class="perf-kpi-val">${analytics.totalViews != null ? formatNumber(analytics.totalViews) : '—'}</div>
              <div class="perf-kpi-trend" style="color:${analytics.totalViews != null ? '#18C99A' : '#6C7A8D'};">
                ${analytics.totalViews != null ? '● Observed via Meta' : 'Pending platform poll'}
              </div>
            </div>
          </div>
          <div class="perf-kpi-sub">Total verified video & post impressions</div>
        </div>

        <!-- 2. Unique Reach -->
        <div class="perf-kpi-card">
          <div class="perf-kpi-card-header">Unique Reach</div>
          <div class="perf-kpi-card-main">
            ${perfGauge(analytics.totalReach != null ? 100 : null, '#16B8E8')}
            <div>
              <div class="perf-kpi-val">${analytics.totalReach != null ? formatNumber(analytics.totalReach) : '—'}</div>
              <div class="perf-kpi-trend" style="color:${analytics.totalReach != null ? '#18C99A' : '#6C7A8D'};">
                ${(analytics.totalReach && analytics.totalViews) ? 'Freq: ' + (analytics.totalViews / analytics.totalReach).toFixed(2) + 'x per user' : 'Distinct accounts'}
              </div>
            </div>
          </div>
          <div class="perf-kpi-sub">Unique audience accounts reached</div>
        </div>

        <!-- 3. Engagement Rate -->
        <div class="perf-kpi-card">
          <div class="perf-kpi-card-header">Engagement Rate</div>
          <div class="perf-kpi-card-main">
            ${perfGauge(parseFloat(analytics.engagementRate) || null, '#18C99A')}
            <div>
              <div class="perf-kpi-val">${analytics.engagementRate}</div>
              <div class="perf-kpi-trend" style="color:${analytics.totalEngagements > 0 ? '#18C99A' : '#6C7A8D'};">
                ${analytics.totalEngagements > 0 ? '▲ ' + formatNumber(analytics.totalEngagements) + ' actions' : 'No interactions recorded'}
              </div>
            </div>
          </div>
          <div class="perf-kpi-sub">Interactions / Views (Meta benchmark)</div>
        </div>

        <!-- 4. Positive Sentiment -->
        <div class="perf-kpi-card">
          <div class="perf-kpi-card-header">Positive Sentiment</div>
          <div class="perf-kpi-card-main">
            ${perfGauge(null, '#6C7A8D', 'N/A')}
            <div>
              <div class="perf-kpi-val" style="color:#818D9D;">N/A</div>
              <div class="perf-kpi-trend" style="color:#6C7A8D;">API Not Configured</div>
            </div>
          </div>
          <div class="perf-kpi-sub">NLP sentiment model not enabled</div>
        </div>

        <!-- 5. Total Conversions -->
        <div class="perf-kpi-card">
          <div class="perf-kpi-card-header">Total Conversions</div>
          <div class="perf-kpi-card-main">
            ${perfIconBox('circleCheck', '#6C7A8D')}
            <div>
              <div class="perf-kpi-val" style="color:#818D9D;">N/A</div>
              <div class="perf-kpi-trend" style="color:#6C7A8D;">Pixel Not Connected</div>
            </div>
          </div>
          <div class="perf-kpi-sub">Web conversion tracking not connected</div>
        </div>

        <!-- 6. Earned Media Value -->
        <div class="perf-kpi-card">
          <div class="perf-kpi-card-header">Earned Media Value</div>
          <div class="perf-kpi-card-main">
            ${perfIconBox('dollar', '#6C7A8D')}
            <div>
              <div class="perf-kpi-val" style="color:#818D9D;">N/A</div>
              <div class="perf-kpi-trend" style="color:#6C7A8D;">Model Not Configured</div>
            </div>
          </div>
          <div class="perf-kpi-sub">PR value multiplier not active</div>
        </div>

        <!-- 7. Blended ROAS -->
        <div class="perf-kpi-card">
          <div class="perf-kpi-card-header">Blended ROAS</div>
          <div class="perf-kpi-card-main">
            ${perfIconBox('target', '#6C7A8D')}
            <div>
              <div class="perf-kpi-val" style="color:#818D9D;">N/A</div>
              <div class="perf-kpi-trend" style="color:#6C7A8D;">Paid Ads Not Linked</div>
            </div>
          </div>
          <div class="perf-kpi-sub">Paid spend tracking not connected</div>
        </div>
      </div>

      <!-- ROW 1 — THREE ANALYTICS PANELS -->
      <div class="perf-analytics-grid-row">
        <!-- Panel A: Daily Engagement Trend -->
        <div class="perf-box">
          <div class="perf-box-head">
            <div class="perf-box-title">
              <h4>Daily Engagement Trend</h4>
              <p>Total Engagement Actions: ${formatNumber(analytics.totalEngagements)}</p>
            </div>
            <div style="display:flex; align-items:center; gap:12px; font-size:11px; font-weight:700;">
              <span style="color:#FF793D;">● Engagements</span>
              <span style="color:#16B8E8;">● Views</span>
            </div>
          </div>

          <div class="perf-chart-svg-wrap">
            ${renderPerformanceTrendChart(analytics)}
          </div>

          <div class="perf-box-foot">
            <b>Telemetry Status:</b> Verified daily metrics from active publishing jobs.
          </div>
        </div>

        <!-- Panel B: Platform Reach Breakdown (%) -->
        <div class="perf-box">
          <div class="perf-box-head">
            <div class="perf-box-title">
              <h4>Platform Reach Distribution (%)</h4>
              <p>Breakdown across configured social accounts</p>
            </div>
            <div style="font-size:11px; font-weight:700; color:#929EAE;">
              <span>■ Actual Reach %</span>
            </div>
          </div>

          <div class="perf-bars-list">
            ${analytics.platformBreakdown.length > 0 ? analytics.platformBreakdown.map(p => {
              const platformColor = p.platform === 'instagram' ? '#16B8E8' : (p.platform === 'facebook' ? '#4B6BFB' : (p.platform === 'linkedin' ? '#27C7C1' : '#FF793D'));
              return `
                <div class="perf-bar-row">
                  <div class="perf-bar-row-top">
                    <span style="display:flex; align-items:center; gap:6px; text-transform:capitalize;">${icon(p.platform === 'instagram' ? 'instagram' : (p.platform === 'facebook' ? 'facebook' : 'globe'))} ${e(p.platform)}</span>
                    <span style="color:${platformColor}; font-weight:750;">${p.percentage}% <small style="color:#6C7A8D; font-weight:500;">(${formatNumber(p.reach)} Reach • ${p.posts} Posts)</small></span>
                  </div>
                  <div class="perf-bar-track">
                    <div class="perf-bar-fill" style="width:${Math.max(4, parseFloat(p.percentage) || 0)}%; background:${platformColor};"></div>
                  </div>
                </div>
              `;
            }).join('') : `
              <div style="padding:24px; text-align:center; color:#6C7A8D; font-size:13px;">
                No platform reach observations recorded yet.
              </div>
            `}
          </div>

          <div class="perf-box-foot">
            Platform shares reflect observed Meta Graph API post reach.
          </div>
        </div>

        <!-- Panel C: Brand Distribution & Sentiment Status -->
        <div class="perf-box">
          <div class="perf-box-head">
            <div class="perf-box-title">
              <h4>Portfolio Content Share</h4>
              <p>Distribution Across Connected Brands</p>
            </div>
          </div>

          <!-- Segmented Horizontal Bar -->
          <div class="perf-sov-segments">
            ${analytics.brandBreakdown.map((b, i) => {
              const colors = ['#FF793D', '#16B8E8', '#18C99A', '#9675F5', '#F2BD59'];
              return `<div style="width:${Math.max(4, parseFloat(b.percentage))}%; background:${colors[i % colors.length]};" title="${e(brandName(b.brand))}: ${b.percentage}%"></div>`;
            }).join('')}
          </div>

          <div class="perf-sov-legend-list">
            ${analytics.brandBreakdown.map((b, i) => {
              const colors = ['#FF793D', '#16B8E8', '#18C99A', '#9675F5', '#F2BD59'];
              return `
                <div class="perf-sov-legend-row">
                  <span><span style="color:${colors[i % colors.length]};">●</span> <b>${e(brandName(b.brand))}</b></span>
                  <div>
                    <b style="color:#F3F5F7;">${b.percentage}%</b>
                    <span class="perf-sov-rank-badge">#${i + 1} Rank</span>
                  </div>
                </div>
              `;
            }).join('')}
          </div>

          <!-- Audience Sentiment Status -->
          <div style="margin-top:14px; padding-top:10px; border-top:1px solid #202834;">
            <div style="font-size:12px; font-weight:750; color:#F3F5F7; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:4px;">
              Audience Sentiment Status
            </div>
            <div style="font-size:12px; color:#818D9D; padding:6px 0;">
              External sentiment listening API is not configured in backend. Ready for integration.
            </div>
          </div>

          <div class="perf-box-foot">
            Calculated from internal portfolio publishing records.
          </div>
        </div>
      </div>

      <!-- ROW 2 — THREE INFORMATION PANELS -->
      <div class="perf-analytics-grid-row">
        <!-- Panel A: Top Performing Campaign Posts Table -->
        <div class="perf-box">
          <div class="perf-box-head">
            <div class="perf-box-title">
              <h4>Top Performing Campaign Posts</h4>
              <p>Ranked by Engagement & Verified Views</p>
            </div>
          </div>

          <table class="perf-posts-table">
            <thead>
              <tr>
                <th>Post ID</th>
                <th>Platform</th>
                <th>Title / Topic</th>
                <th>Views</th>
                <th>Engagements</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              ${analytics.posts.length > 0 ? analytics.posts.slice(0, 5).map(p => {
                const engTotal = (Number(p.likes) || 0) + (Number(p.comments) || 0) + (Number(p.saved) || 0) + (Number(p.shares) || 0);
                return `
                  <tr>
                    <td style="color:#FF793D; font-weight:750;">#${e(String(p.id || '').slice(-6).toUpperCase())}</td>
                    <td><span style="display:inline-flex; align-items:center; gap:4px; text-transform:capitalize;">${icon(p.platform === 'instagram' ? 'instagram' : (p.platform === 'facebook' ? 'facebook' : 'globe'))} ${e(p.platform)}</span></td>
                    <td style="max-width:200px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;" title="${e(p.title || p.topic || '')}">${e(p.title || p.topic || 'Published Post')}</td>
                    <td style="font-weight:750;">${p.views != null ? formatNumber(p.views) : '—'}</td>
                    <td style="color:#18C99A; font-weight:750;">${formatNumber(engTotal)}</td>
                    <td><span class="tag good">Observed</span></td>
                  </tr>
                `;
              }).join('') : `
                <tr>
                  <td colspan="6" style="text-align:center; padding:24px; color:#818D9D;">No published posts with performance observations found for current filters.</td>
                </tr>
              `}
            </tbody>
          </table>

          <div class="perf-box-foot">
            Showing ${Math.min(5, analytics.posts.length)} of ${analytics.posts.length} published posts with insights
          </div>
        </div>

        <!-- Panel B: Audience Demographics & Hashtags -->
        <div class="perf-box">
          <div class="perf-box-head">
            <div class="perf-box-title">
              <h4>Audience & Hashtag Telemetry</h4>
              <p>Published Content Distribution</p>
            </div>
          </div>

          <div style="font-size:12px; color:#818D9D; margin-bottom:12px; padding:8px; background:rgba(255,255,255,0.02); border-radius:6px;">
            Audience age and gender telemetry requires Meta Insights demographics API authorization.
          </div>

          <!-- Top Campaign Hashtags -->
          <div style="border-top:1px solid #202834; padding-top:10px;">
            <div style="font-size:12px; font-weight:750; color:#F3F5F7; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:8px;">
              Active Campaign Hashtags
            </div>
            <div style="display:flex; flex-direction:column; gap:6px; font-size:12px;">
              ${analytics.topHashtags.length > 0 ? analytics.topHashtags.map(h => `
                <div style="display:flex; justify-content:space-between; align-items:center;">
                  <span style="color:#16B8E8; font-weight:750;">${e(h.tag)}</span>
                  <span style="color:#929EAE;">${h.count} post${h.count === 1 ? '' : 's'} included</span>
                </div>
              `).join('') : `
                <span style="color:#6C7A8D;">No hashtags detected in current published copy.</span>
              `}
            </div>
          </div>

          <div class="perf-box-foot">
            Extracted from active published content records.
          </div>
        </div>

        <!-- Panel C: Real-Time Alerts & Spikes -->
        <div class="perf-box">
          <div class="perf-box-head">
            <div class="perf-box-title">
              <h4>Real-Time Alerts & Health</h4>
              <p>Operational Anomaly Detection</p>
            </div>
            <button class="panel-link" data-action="navigate" data-target="operations">View Health ↗</button>
          </div>

          <div style="display:flex; flex-direction:column; gap:8px;">
            ${(state.ops.alerts && state.ops.alerts.length > 0) ? state.ops.alerts.map(a => `
              <div class="perf-alert-card warning">
                <div class="perf-alert-title" style="color:#F4B942;">
                  <span>${icon('alert')} ${e(String(a.kind || 'OPERATIONAL ALERT').toUpperCase().replaceAll('_', ' '))}</span>
                </div>
                <div class="perf-alert-desc">Brand: ${e(brandName(a.brand || 'all'))} • Count: ${e(a.count || 1)} requiring operator attention.</div>
              </div>
            `).join('') : `
              <div class="perf-alert-card success">
                <div class="perf-alert-title" style="color:#18C99A;">
                  <span>${icon('circleCheck')} ALL PIPELINES OPERATIONAL</span>
                </div>
                <div class="perf-alert-desc">Zero publishing failures or event delivery anomalies recorded.</div>
              </div>
            `}
          </div>

          <div class="perf-box-foot">
            Telemetry auto-synced with Social Studio operational state.
          </div>
        </div>
      </div>

      <!-- Unified Comment & Reply Inbox (YouTube + Meta) -->
      <div class="perf-box" style="margin-top:18px;">
        <div class="perf-box-head">
          <div class="perf-box-title">
            <h4>Unified Comment &amp; Reply Inbox</h4>
            <p>Moderate live comments across YouTube, Instagram, and Facebook from one view</p>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            ${['all', 'youtube', 'instagram', 'facebook'].map(pf => `
              <button type="button" class="btn btn-sm ${(state.inboxPlatform || 'all') === pf ? 'btn-primary' : 'btn-subtle'}" data-action="filter-inbox-platform" data-platform="${pf}">
                ${pf === 'all' ? 'All Channels' : pf.charAt(0).toUpperCase() + pf.slice(1)}
              </button>
            `).join('')}
          </div>
        </div>
        ${(() => {
          const pf = state.inboxPlatform || 'all';
          const publishedJobs = (state.jobs || [])
            .filter(j => ['published', 'completed'].includes(String(j.status || '').toLowerCase()) || j.remote_post_id || j.permalink)
            .filter(j => pf === 'all' || String(j.platform || '').toLowerCase() === pf)
            .slice(0, 8);
          if (!publishedJobs.length) {
            return '<div class="muted" style="padding:18px; text-align:center;">No published posts found for this channel filter yet.</div>';
          }
          return `<div class="card-list">${publishedJobs.map(j => {
            const plat = String(j.platform || 'instagram').toLowerCase();
            const contentItem = (state.content || []).find(c => c.id === j.content_id);
            const title = trunc(contentItem?.caption || j.caption || j.remote_post_id || 'Published post', 64);
            return `
              <div class="setting-row" style="gap:10px; flex-wrap:wrap;">
                <div>
                  <strong>${e(title)}</strong>
                  <small>${e(plat.toUpperCase())} · ${e(j.account_label || j.account_id || '')} · ${j.published_at ? e(new Date(j.published_at).toLocaleString()) : 'Published'}</small>
                </div>
                <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
                  ${plat === 'youtube' && j.remote_post_id && j.account_id ? `
                    <button type="button" class="btn btn-sm btn-primary" data-action="yt-comments" data-account="${e(j.account_id)}" data-video="${e(j.remote_post_id)}">Comments &amp; AI Reply</button>
                  ` : ''}
                  ${j.permalink ? `<a class="btn btn-sm btn-subtle" href="${e(j.permalink)}" target="_blank" rel="noopener noreferrer">Open Post ↗</a>` : ''}
                </div>
              </div>
            `;
          }).join('')}</div>`;
        })()}
      </div>

      <!-- Bottom Intelligence Strip -->
      <div class="perf-bottom-strip">
        <div class="perf-bottom-strip-left">
          ${icon('circleCheck')}
          <span>PERFORMANCE TELEMETRY SYNCHRONIZED</span>
        </div>

        <div class="perf-bottom-strip-metrics">
          <span>Observed Posts: <strong>${analytics.posts.length}</strong></span>
          <span>Verified Reach: <strong>${analytics.totalReach != null ? formatNumber(analytics.totalReach) : '—'}</strong></span>
          <span>Total Interactions: <strong>${formatNumber(analytics.totalEngagements)}</strong></span>
          <span>Best Channel: <strong style="color:#FF793D;">${e(bestPlatform)}</strong></span>
        </div>

        <div class="perf-bottom-kpi-pill">
          <span>● STATUS: CONNECTED</span>
        </div>
      </div>

      <!-- Marketing Learning & Fatigue Intelligence (Descriptive / Non-Causal) -->
      ${(() => {
        const learn = state.learning || computeDemoLearning(state.learningBrand === 'all' ? null : state.learningBrand);
        return `
          <section class="panel panel-pad" style="margin-top:18px;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:12px; flex-wrap:wrap; margin-bottom:14px;">
              <div>
                <div class="eyebrow">LEARNING SYSTEM · CORRELATIONAL ANALYTICS</div>
                <h3 style="margin:2px 0 4px;">Content Themes, Formats &amp; Fatigue Signals</h3>
                <p class="muted" style="margin:0; font-size:13px;">
                  ${e(learn.causal_disclaimer || 'Observed metrics reflect descriptive correlations and do not establish causal proof.')}
                </p>
              </div>
              <select class="select" id="learningBrandSelect" aria-label="Filter learning intelligence by brand">
                <option value="all" ${state.learningBrand === 'all' ? 'selected' : ''}>Workspace Summary (Per-Brand Isolated)</option>
                ${getKnownBrands().map(b => {
                  const rec = getBrandRecord(b);
                  return `<option value="${e(rec.id)}" ${state.learningBrand === rec.id || state.learningBrand === b ? 'selected' : ''}>${e(rec.name)}</option>`;
                }).join('')}
              </select>
            </div>

            <div class="intel-grid-2">
              <div class="panel panel-pad" style="background:var(--bg-surface-elevated);">
                <div class="eyebrow">HIGH-PERFORMING THEMES &amp; FORMATS</div>
                <div style="margin-top:8px; display:grid; gap:6px; font-size:13px;">
                  ${(learn.top_themes || []).slice(0, 4).map(t => `
                    <div style="display:flex; justify-content:space-between; gap:8px;">
                      <b>${e(t.theme)}</b>
                      <span class="muted">Avg Reach: ${t.avg_reach != null ? formatNumber(t.avg_reach) : '—'} · Posts: ${e(t.posts)}</span>
                    </div>
                  `).join('') || '<span class="muted">No theme telemetry observed yet.</span>'}
                </div>
                <div style="margin-top:12px; padding-top:10px; border-top:1px solid var(--border-subtle); display:grid; gap:6px; font-size:13px;">
                  ${(learn.best_formats || []).map(f => `
                    <div style="display:flex; justify-content:space-between;">
                      <span>Format: <b>${e(String(f.format).toUpperCase())}</b></span>
                      <span class="muted">Avg Reach: ${f.avg_reach != null ? formatNumber(f.avg_reach) : '—'} (${e(f.posts)} post(s))</span>
                    </div>
                  `).join('') || '<span class="muted">Publish across Reels, Carousels, Stories &amp; Images to compare formats.</span>'}
                </div>
              </div>

              <div class="panel panel-pad" style="background:var(--bg-surface-elevated);">
                <div class="eyebrow">CONTENT FATIGUE, REPETITION &amp; CAMPAIGNS</div>
                <div style="margin-top:8px; display:grid; gap:8px; font-size:13px;">
                  ${(learn.content_fatigue || []).map(f => `
                    <div class="notice warn">⚠ ${e(f.note)}</div>
                  `).join('') || '<div class="notice info">✓ No format over-concentration fatigue detected.</div>'}
                  ${(learn.repetitive_topics || []).length ? `
                    <div class="notice warn">⚠ ${e(learn.repetitive_topics.length)} repetitive topic pair(s) flagged for future variation.</div>
                  ` : ''}
                  ${(learn.recommendations || []).map(r => `<p class="muted" style="margin:0; font-size:12.5px;">• ${e(r)}</p>`).join('')}
                </div>
              </div>
            </div>
          </section>
        `;
      })()}
    </div>
  `;
}

// --------------------------------------------------------------------------
// 14B. SCREEN 7B: AI MARKETING INTELLIGENCE & AUTOMATION HUB (MASTER 03)
// --------------------------------------------------------------------------
function renderIntelligence() {
  const known = getKnownBrands();
  const activeRef = state.intelBrand || known[0] || 'yuj-foundation';
  const { brand, profile } = getBrandProfileFields(activeRef);
  const dash = state.intelDashboard || {};
  const learning = state.learning || computeDemoLearning(brand.id);
  const recs = Array.isArray(state.intelRecommendations) ? state.intelRecommendations : [];
  const competitors = Array.isArray(dash.competitor_intelligence?.benchmarks) ? dash.competitor_intelligence.benchmarks : [];
  const opportunities = dash.competitor_intelligence?.content_opportunities || [];
  const autoLevel = Number(profile.automation_level || 2);
  const autoPolicy = profile.automation_policy || {};
  const autoLabels = {
    1: 'Level 1 — AI Assistance (Suggestions Only)',
    2: 'Level 2 — AI Content Production (Human Approval)',
    3: 'Level 3 — Approved Automation (Schedule Approved Only)',
    4: 'Level 4 — Controlled Optimization (Human Strategy Sign-off)'
  };

  return pageHead(
    'AI MARKETING INTELLIGENCE',
    'Brand-grounded strategy, assistant & self-improvement.',
    'Persistent brand memory, competitor benchmarks, evidence-backed recommendations, and Level 1–4 automation governance.',
    `
      <select class="select" id="intelHubBrandSelect" aria-label="Select brand for Intelligence Hub">
        ${known.map(b => {
          const rec = getBrandProfileFields(b).brand;
          return `<option value="${e(rec.id)}" ${(brand.id === rec.id || activeRef === b) ? 'selected' : ''}>${e(rec.name)}</option>`;
        }).join('')}
      </select>
      <button type="button" class="btn btn-subtle" data-action="edit-brand-profile" data-id="${e(brand.id)}">${icon('sliders')} Brand Knowledge</button>
    `
  ) + `
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-top"><span class="stat-label">Automation Level</span><span class="stat-icon">${icon('shield')}</span></div>
        <div class="stat-number">L${autoLevel}</div>
        <div class="stat-sub">${e(autoLabels[autoLevel] || autoLabels[2])}</div>
      </div>
      <div class="stat-card">
        <div class="stat-top"><span class="stat-label">Learning Confidence</span><span class="stat-icon">${icon('activity')}</span></div>
        <div class="stat-number">${e(String(learning.confidence_level || 'low').toUpperCase())}</div>
        <div class="stat-sub">${e(learning.observed_with_insights || 0)} observed post(s) with Insights</div>
      </div>
      <div class="stat-card">
        <div class="stat-top"><span class="stat-label">Quality Gate</span><span class="stat-icon">${icon('check')}</span></div>
        <div class="stat-number">${e(dash.quality_overview?.avg_score ?? '—')}</div>
        <div class="stat-sub">Min required: ${e(autoPolicy.min_quality_score || 0)}/100</div>
      </div>
      <div class="stat-card">
        <div class="stat-top"><span class="stat-label">Competitor Benchmarks</span><span class="stat-icon">${icon('target')}</span></div>
        <div class="stat-number">${formatNumber(competitors.length)}</div>
        <div class="stat-sub">${formatNumber(recs.length)} AI recommendation(s)</div>
      </div>
    </div>

    <div class="intel-grid-2" style="margin-top:20px;">
      <!-- Centralized AI Marketing Assistant -->
      <section class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>AI Marketing Operations Assistant</h2>
            <p>Scoped strictly to <b>${e(brand.name)}</b> and your permitted workspace roles</p>
          </div>
          <span class="tag good">${icon('zap')} Workspace Scoped</span>
        </div>
        <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:10px;">
          ${[
            ['Develop next month marketing strategy', 'Next Month Strategy'],
            ['Generate weekly content calendar', 'Weekly Calendar'],
            ['Prepare a reel script for our core product', 'Reel Script'],
            ['Analyze previous month performance and underperforming posts', 'Analyze Performance'],
            ['Compare brand performance across workspace', 'Compare Brands']
          ].map(([pText, lbl]) => `
            <button type="button" class="btn btn-sm btn-subtle" data-action="assistant-quick-prompt" data-prompt="${e(pText)}">${e(lbl)}</button>
          `).join('')}
        </div>
        <form id="aiAssistantForm" data-brand-id="${e(brand.id)}" class="form-stack">
          <textarea id="aiAssistantPrompt" name="prompt" rows="3" required placeholder="Ask e.g. 'Develop next month strategy for our flagship product' or 'Identify underperforming content'...">${e(state.lastAssistantPrompt || '')}</textarea>
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
            <label class="checkbox-line"><input type="checkbox" name="execute_action" checked /><span>Create draft artifacts (still requires human approval)</span></label>
            <button type="submit" class="btn btn-primary btn-sm">${icon('sparkles')} Ask Assistant</button>
          </div>
        </form>
        ${state.assistantResult ? `
          <div class="panel panel-pad" style="margin-top:14px; background:var(--bg-surface-elevated);">
            <div style="display:flex; justify-content:space-between; gap:8px; margin-bottom:6px;">
              <span class="tag good">${e(state.assistantResult.detected_intent)}</span>
              <span class="muted" style="font-size:12px;">Action: ${e(state.assistantResult.action_taken)} · Est. ${e(state.assistantResult.estimated_tokens || 0)} tokens</span>
            </div>
            <p style="margin:4px 0; font-size:13.5px;">${e(state.assistantResult.summary)}</p>
          </div>
        ` : ''}
      </section>

      <!-- Automation Level 1-4 Controls -->
      <section class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>Automation &amp; Approval Governance</h2>
            <p>Control autonomous scope per brand without bypassing approval gates</p>
          </div>
        </div>
        <form id="automationPolicyForm" data-brand-id="${e(brand.id)}" class="form-stack">
          <label class="form-label">Automation Level
            <select name="automation_level">
              ${[1, 2, 3, 4].map(lvl => `<option value="${lvl}" ${autoLevel === lvl ? 'selected' : ''}>${e(autoLabels[lvl])}</option>`).join('')}
            </select>
          </label>
          <div class="intel-grid-2">
            <label class="form-label">Min Quality Score Gate (0-100) <input type="number" name="min_quality_score" min="0" max="100" value="${e(String(autoPolicy.min_quality_score ?? 0))}" /></label>
            <label class="form-label">Daily Post Cap <input type="number" name="daily_post_cap" min="1" max="20" value="${e(String(autoPolicy.daily_post_cap ?? 3))}" /></label>
          </div>
          <label class="checkbox-line"><input type="checkbox" name="require_human_strategy_approval" ${autoPolicy.require_human_strategy_approval !== false ? 'checked' : ''} /><span>Require human approval before applying strategy updates</span></label>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button type="submit" class="btn btn-primary btn-sm">Save Automation Policy</button>
            <button type="button" class="btn btn-subtle btn-sm" data-action="run-approved-automation" data-id="${e(brand.id)}" ${autoLevel >= 3 ? '' : 'disabled'}>Run Level 3 Approved Scheduler</button>
          </div>
        </form>
      </section>
    </div>

    <div class="intel-grid-2" style="margin-top:20px;">
      <!-- Self-Improving Feedback Recommendations -->
      <section class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>Self-Improving Recommendations</h2>
            <p>Evidence-backed adjustments grounded in observed analytics &amp; fatigue signals</p>
          </div>
          <button type="button" class="btn btn-sm btn-subtle" data-action="generate-recommendations" data-id="${e(brand.id)}">${icon('refresh')} Refresh Recommendations</button>
        </div>
        <div class="card-list">
          ${recs.length ? recs.map(r => `
            <div class="setting-row" style="align-items:flex-start; gap:10px;">
              <div>
                <strong>${e(r.title)} <span class="tag">${e(r.confidence_level)}</span> ${tag(r.status)}</strong>
                <small>${e(r.recommendation)}</small>
              </div>
              ${r.status === 'pending' ? `
                <div style="display:flex; gap:6px;">
                  <button type="button" class="btn btn-sm btn-primary" data-action="apply-recommendation" data-id="${e(r.id)}">Apply</button>
                  <button type="button" class="btn btn-sm btn-subtle" data-action="dismiss-recommendation" data-id="${e(r.id)}">Dismiss</button>
                </div>
              ` : ''}
            </div>
          `).join('') : '<div class="queue-empty">Click Refresh Recommendations to analyze historical brand performance.</div>'}
        </div>
      </section>

      <!-- Competitor & Market Intelligence -->
      <section class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>Competitor &amp; Market Intelligence</h2>
            <p>Public observations &amp; official API benchmarks (no unauthorized scraping)</p>
          </div>
        </div>
        <form id="competitorForm" data-brand-id="${e(brand.id)}" class="form-stack" style="margin-bottom:12px;">
          <div class="intel-grid-2">
            <input type="text" name="competitor_name" required placeholder="Competitor name" />
            <input type="text" name="handle" placeholder="@handle" />
          </div>
          <div class="intel-grid-2">
            <input type="text" name="content_themes" placeholder="Observed themes (comma-separated)" />
            <button type="submit" class="btn btn-subtle btn-sm">Add Public Benchmark</button>
          </div>
        </form>
        <div class="card-list">
          ${opportunities.map(o => `
            <div class="notice info" style="margin-bottom:6px;">
              ${icon('sparkles')} <div><b>Opportunity · ${e(o.topic)}:</b> ${e(o.reason)}</div>
            </div>
          `).join('')}
          ${competitors.map(c => `
            <div class="setting-row">
              <div><strong>${e(c.competitor_name)} (${e(c.platform)})</strong><small>Themes: ${e((c.content_themes || []).join(', ') || 'General')}</small></div>
              <span class="tag">${e(c.source_type)}</span>
            </div>
          `).join('')}
        </div>
      </section>
    </div>

    <section class="panel panel-pad" style="margin-top:20px;">
      <div class="panel-head">
        <div>
          <h2>YouTube @handle Outlier Scanner &amp; Winning Hook Bank</h2>
          <p>Scan recent uploads via YouTube Data API to find 3x+ median viral Shorts and extract proven opening hooks</p>
        </div>
      </div>
      <form id="ytOutlierForm" data-brand-id="${e(brand.id)}" style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:14px;">
        <input type="text" name="handle" placeholder="@channelhandle (e.g. @GoogleDevelopers)" required style="flex:1; min-width:220px;" />
        <button type="submit" class="btn btn-primary btn-sm">Scan Outliers</button>
      </form>
      ${state.ytOutliersResult ? `
        <div class="muted" style="font-size:12.5px; margin-bottom:10px;">
          Channel: <strong>${e(state.ytOutliersResult.channel?.title || state.ytOutliersResult.channel?.handle)}</strong> · Scanned: ${e(state.ytOutliersResult.videos_scanned)} · Median Views: ${formatNumber(state.ytOutliersResult.median_views)}
        </div>
        ${(state.ytOutliersResult.hooks || []).length ? `
          <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:12px;">
            ${state.ytOutliersResult.hooks.map(h => `<span class="tag">${e(h)}</span>`).join('')}
          </div>
        ` : ''}
        <div class="stack-list">
          ${(state.ytOutliersResult.outliers || []).map(v => `
            <div class="setting-row">
              <div>
                <strong>${e(v.title)}</strong>
                <div class="muted" style="font-size:12px;">${formatNumber(v.views)} views · ${formatNumber(v.likes)} likes · <a href="${e(v.url)}" target="_blank" rel="noopener noreferrer">Watch ↗</a></div>
              </div>
              <span class="tag good">${e(v.multiplier)}x outlier</span>
            </div>
          `).join('')}
        </div>
      ` : '<p class="muted">Enter a YouTube @handle above to extract viral outliers and hooks.</p>'}
    </section>
  `;
}

function renderEcosystem() {
  const offers = state.ecosystemOffers || [];
  const personas = state.ecosystemPersonas || [];
  const events = state.ecosystemEvents || [];
  const fieldLeads = state.ecosystemFieldLeads || [];
  const campaigns = state.campaigns || [];
  const attr = state.ecosystemCampaignAttr;

  const lifecycles = state.phase2Lifecycle || [];
  const crm = state.phase2Crm || [];
  const tasks = state.phase2Tasks || [];
  const dash = state.phase3Dashboard || {};
  const lcTab = state.ecoLifecycleTab || 'startup_venture';
  const batches = lifecycles.filter(l => l.template_type === 'gurukul_batch');
  const ventures = lifecycles.filter(l => l.template_type === 'startup_venture');
  const stocks = lifecycles.filter(l => l.template_type === 'product_stock');
  const lowStocks = stocks.filter(s => s.stage === 'low_stock' || s.stage === 'out_of_stock');
  const fullBatches = batches.filter(b => b.ads_paused || b.stage === 'seats_full');
  const mentorsCount = crm.filter(c => c.account_type === 'startup_mentor').length;
  const completedTasks = tasks.filter(t => t.status === 'completed').length;
  const escalatedTasks = tasks.filter(t => t.status === 'escalated').length;
  const taskPct = tasks.length ? Math.round((completedTasks / tasks.length) * 100) : 0;

  const chevronStages = lcTab === 'gurukul_batch'
    ? [
        { key: 'draft', label: 'Draft', count: batches.filter(b => b.stage === 'draft').length, cls: 'is-done' },
        { key: 'launch', label: 'Launch', count: batches.filter(b => b.stage === 'launch').length, cls: 'is-done' },
        { key: 'active', label: 'Active', count: batches.filter(b => b.stage === 'active').length, cls: 'is-active' },
        { key: 'seats_full', label: 'Seats Full', count: fullBatches.length, cls: 'is-active' },
        { key: 'closed', label: 'Closed', count: batches.filter(b => b.stage === 'closed').length, cls: 'is-idle' },
      ]
    : lcTab === 'product_stock'
      ? [
          { key: 'in_stock', label: 'In Stock', count: stocks.filter(s => s.stage === 'in_stock').length, cls: 'is-active' },
          { key: 'low_stock', label: 'Low Stock', count: stocks.filter(s => s.stage === 'low_stock').length, cls: 'is-done' },
          { key: 'out_of_stock', label: 'Out of Stock', count: stocks.filter(s => s.stage === 'out_of_stock').length, cls: 'is-idle' },
        ]
      : [
          { key: 'idea', label: 'Idea & Screen', count: ventures.filter(v => ['idea', 'screening'].includes(v.stage)).length, cls: 'is-done' },
          { key: 'validation', label: 'Validation', count: ventures.filter(v => v.stage === 'validation').length, cls: 'is-done' },
          { key: 'prototype_mvp', label: 'Prototype/MVP', count: ventures.filter(v => v.stage === 'prototype_mvp').length, cls: 'is-done' },
          { key: 'incubation', label: 'Incubation', count: ventures.filter(v => v.stage === 'incubation').length, cls: 'is-done' },
          { key: 'business_launch', label: 'Product Launch', count: ventures.filter(v => v.stage === 'business_launch').length, cls: 'is-active' },
          { key: 'growth', label: 'Growth & Scale', count: ventures.filter(v => ['growth', 'scale_exit'].includes(v.stage)).length, cls: 'is-idle' },
        ];

  const funnelCounts = [
    { lbl: 'See Yuj', val: Math.max(state.content.length, offers.length, 1) },
    { lbl: 'Trust Yuj', val: state.content.filter(c => c.status === 'approved' || c.status === 'published').length },
    { lbl: 'Find Yuj', val: crm.filter(c => c.account_type === 'b2b').length },
    { lbl: 'Buy Yuj', val: dash.sales?.d2c_orders_count ?? 0 },
    { lbl: 'Talk About', val: state.jobs.filter(j => j.status === 'published').length },
    { lbl: 'Recommend', val: dash.sales?.sales_pro_handoffs_sent ?? 0 },
    { lbl: 'Buy Again', val: crm.filter(c => ['converted', 'active_partner', 'retention'].includes(c.stage)).length },
    { lbl: 'Track', val: dash.marketing?.offline_qr_attributed_leads ?? fieldLeads.length },
  ];
  const maxFunnel = Math.max(1, ...funnelCounts.map(f => f.val));

  return `
    <div class="yuj-exec-topbar">
      <div>
        <h1 style="margin:0; font-size:20px; letter-spacing:0.03em; text-transform:uppercase;">Entity Lifecycle Engine &amp; Business Outcomes (Steps 1 – 15)</h1>
      </div>
      <div class="yuj-exec-pills">
        <span class="yuj-exec-pill is-live">● Live Engine</span>
        <span class="yuj-exec-pill">3 Lifecycle Templates Connected</span>
        <span class="yuj-exec-pill">ROI &amp; Attribution Active</span>
      </div>
    </div>

    <div class="yuj-kpi-strip">
      <div class="yuj-kpi-tile">
        <div class="yuj-kpi-tile-head"><span>D2C Revenue (Attributed)</span><span class="tag good">₹</span></div>
        <div class="yuj-kpi-tile-val">₹${formatNumber(dash.sales?.d2c_revenue_inr ?? 0)}</div>
        <div class="yuj-kpi-tile-sub">QR Attributed Leads: ${e(dash.marketing?.offline_qr_attributed_leads ?? fieldLeads.length)}</div>
      </div>
      <div class="yuj-kpi-tile">
        <div class="yuj-kpi-tile-head"><span>Gurukul Cohort Batches</span><span class="tag">Step 11</span></div>
        <div class="yuj-kpi-tile-val">${formatNumber(batches.length)}</div>
        <div class="yuj-kpi-tile-sub">${fullBatches.length} Seats Full (Ads Auto-Paused)</div>
      </div>
      <div class="yuj-kpi-tile">
        <div class="yuj-kpi-tile-head"><span>Startup Studio Ventures</span><span class="tag">Step 11</span></div>
        <div class="yuj-kpi-tile-val">${formatNumber(ventures.length)}</div>
        <div class="yuj-kpi-tile-sub">Mentors &amp; Founders in CRM: ${mentorsCount}</div>
      </div>
      <div class="yuj-kpi-tile">
        <div class="yuj-kpi-tile-head"><span>Physical Product Inventory</span><span class="tag ${lowStocks.length ? 'warn' : 'good'}">${lowStocks.length ? 'Alert' : 'OK'}</span></div>
        <div class="yuj-kpi-tile-val">${formatNumber(stocks.length)}</div>
        <div class="yuj-kpi-tile-sub">SKUs · Low-Stock Alerts: ${lowStocks.length}</div>
      </div>
    </div>

    <div class="grid-2" style="gap:16px; margin-bottom:16px;">
      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>Step 11: Entity Lifecycle Engine (Multi-Template Tracker)</h3>
        </div>
        <div class="yuj-seg-tabs">
          <button type="button" class="yuj-seg-tab ${lcTab === 'gurukul_batch' ? 'is-active' : ''}" data-action="eco-lifecycle-tab" data-tab="gurukul_batch">Gurukul Cohort Batches</button>
          <button type="button" class="yuj-seg-tab ${lcTab === 'startup_venture' ? 'is-active' : ''}" data-action="eco-lifecycle-tab" data-tab="startup_venture">Startup Studio Ventures</button>
          <button type="button" class="yuj-seg-tab ${lcTab === 'product_stock' ? 'is-active' : ''}" data-action="eco-lifecycle-tab" data-tab="product_stock">Product Inventory Ledger</button>
        </div>
        <div class="yuj-chevron-flow">
          ${chevronStages.map(st => `
            <div class="yuj-chevron-step">
              <div class="yuj-chevron-bar ${st.cls}">${e(st.label)}</div>
              <div class="yuj-chevron-count">${e(st.count)}</div>
            </div>
          `).join('')}
        </div>
        <div>
          ${fullBatches.map(b => `<div class="yuj-alert-box">Alert: Gurukul Batch <strong>${e(b.name)}</strong> Seats Full (Auto-stop Ads Triggered)</div>`).join('')}
          ${lowStocks.map(s => `<div class="yuj-alert-box">Stock Alert: <strong>${e(s.name)}</strong> (${e(s.current_count)} left · ${e(s.stage)})</div>`).join('')}
          ${!fullBatches.length && !lowStocks.length ? '<div class="muted" style="font-size:12.5px;">No low-stock or seats-full alerts active.</div>' : ''}
        </div>
      </section>

      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <h3>Step 12 &amp; 13: Analytics, Attribution &amp; ROI (8 Marketing Functions)</h3>
        </div>
        <div style="display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:8px; margin-bottom:10px;">
          <div class="stat-card"><span class="muted">Digital Posts</span><strong>${formatNumber(state.jobs.filter(j => j.status === 'published').length)}</strong></div>
          <div class="stat-card"><span class="muted">Offline Mela/Stall</span><strong>${formatNumber(fieldLeads.filter(f => f.source_channel !== 'digital').length)}</strong></div>
          <div class="stat-card"><span class="muted">Store Locator QR</span><strong>${formatNumber(fieldLeads.filter(f => f.source_channel === 'qr_scan').length)}</strong></div>
        </div>
        <div class="yuj-funnel-bars">
          ${funnelCounts.map(fc => {
            const pct = Math.max(12, Math.round((fc.val / maxFunnel) * 100));
            return `
              <div class="yuj-funnel-col">
                <div class="yuj-funnel-val">${e(fc.val)}</div>
                <div class="yuj-funnel-fill" style="height:${pct}%;"></div>
                <div class="yuj-funnel-lbl" title="${e(fc.lbl)}">${e(fc.lbl)}</div>
              </div>
            `;
          }).join('')}
        </div>
        ${state.phase3AbResult ? `<div class="notice info" style="margin-top:10px;">A/B Winner: <strong>${e(state.phase3AbResult.winner)}</strong> · p-value: <code>${e(state.phase3AbResult.p_value)}</code></div>` : ''}
      </section>
    </div>

    <div class="grid-2" style="gap:16px; margin-bottom:20px;">
      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>Step 14: Lifecycle Community &amp; Contribution Loop</h3>
        </div>
        <div style="display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap;">
          <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center; font-size:12px;">
            <span class="tag">Student</span> → <span class="tag">Graduate</span> → <span class="tag good">Alumni</span> → <span class="tag">Volunteer</span> → <span class="tag good">Mentor</span>
          </div>
          <div style="display:flex; gap:18px;">
            <div><strong style="font-size:20px;">${formatNumber(personas.filter(p => p.segment_type === 'gurukul').length)}</strong><div class="muted" style="font-size:11.5px;">Gurukul Personas</div></div>
            <div><strong style="font-size:20px;">${formatNumber(mentorsCount)}</strong><div class="muted" style="font-size:11.5px;">Mentors in CRM</div></div>
          </div>
        </div>
      </section>

      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <h3>Step 13: Live Executive KPIs &amp; Field Escalation</h3>
        </div>
        <div style="display:grid; grid-template-columns:1.4fr 1fr; gap:12px; align-items:stretch;">
          <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
            <div style="display:flex; justify-content:space-between; font-size:12.5px;"><span>Field Task Completion</span><strong>${taskPct}% (${completedTasks}/${tasks.length})</strong></div>
            <div style="height:8px; background:var(--bg-main); border-radius:999px; overflow:hidden;"><div style="height:100%; width:${taskPct}%; background:#10B981;"></div></div>
            <div style="font-size:12px;" class="muted">Events Logged: ${events.length} · Handoffs: ${(state.phase2Handoffs || []).length}</div>
          </div>
          <div class="yuj-escalation-box">
            <div style="font-size:11.5px; color:#FCA5A5; font-weight:700;">Overdue Escalation</div>
            <div style="font-size:24px; font-weight:700; color:#F87171;">${escalatedTasks}</div>
            <div style="font-size:11.5px; color:#FCA5A5;">Critical Overdue Tasks</div>
          </div>
        </div>
      </section>
    </div>

    <div class="grid-2" style="gap:16px; margin-bottom:16px;">
      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>1. Offers &amp; Config Validator</h3>
          <span class="tag">${offers.length} offers</span>
        </div>
        <form id="ecoOfferForm" class="form-stack" style="margin-bottom:14px;">
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <input type="text" name="name" placeholder="Offer name (e.g. Crack Filler 1kg)" required />
            <select name="category">
              <option value="physical_product">Physical Product</option>
              <option value="gurukul_batch">Gurukul Batch</option>
              <option value="startup_venture">Startup Venture</option>
              <option value="service">Service</option>
            </select>
            <select name="customer_mode">
              <option value="both">B2C + B2B (Both)</option>
              <option value="b2c">B2C (Individual)</option>
              <option value="b2b">B2B (Retailer/Distributor)</option>
            </select>
            <select name="kpi_focus">
              <option value="see_yuj">See Yuj (Awareness)</option>
              <option value="trust_yuj">Trust Yuj (Proof)</option>
              <option value="find_yuj">Find Yuj (Locator)</option>
              <option value="buy_yuj">Buy Yuj (Conversion)</option>
              <option value="talk_about_yuj">Talk About Yuj (UGC)</option>
              <option value="recommend_yuj">Recommend Yuj (Channel)</option>
              <option value="buy_again_yuj">Buy Again Yuj (Retention)</option>
              <option value="track_yuj">Track Yuj (Attribution)</option>
            </select>
          </div>
          <button type="submit" class="btn btn-primary btn-sm">Create Offer</button>
        </form>
        <div class="stack-list">
          ${offers.length ? offers.map(o => `
            <div class="setting-row">
              <div>
                <strong>${e(o.name)}</strong>
                <div class="muted" style="font-size:12px;">${e(o.category)} · ${e(o.customer_mode)} · KPI: ${e(o.kpi_focus)}</div>
              </div>
              <div style="display:flex; gap:8px; align-items:center;">
                <span class="tag ${o.is_validated ? 'good' : 'warn'}">${o.is_validated ? 'Validated' : 'Draft'}</span>
                ${!o.is_validated ? `<button type="button" class="btn btn-sm btn-subtle" data-action="eco-validate-offer" data-id="${e(o.id)}">Validate</button>` : ''}
              </div>
            </div>
          `).join('') : '<p class="muted">No offers defined yet.</p>'}
        </div>
      </section>

      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>2. Audience Personas &amp; Journeys</h3>
          <span class="tag">${personas.length} personas</span>
        </div>
        <form id="ecoPersonaForm" class="form-stack" style="margin-bottom:14px;">
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <input type="text" name="name" placeholder="Persona (e.g. Painter / Mason)" required />
            <select name="offer_id">
              <option value="">Link to Offer (Optional)</option>
              ${offers.map(o => `<option value="${e(o.id)}">${e(o.name)}</option>`).join('')}
            </select>
            <select name="segment_type">
              <option value="b2c">B2C Consumer</option>
              <option value="b2b">B2B Partner / Retailer</option>
              <option value="gurukul">Gurukul Learner</option>
            </select>
            <input type="text" name="language" value="hi" placeholder="Language (en, hi)" />
          </div>
          <button type="submit" class="btn btn-primary btn-sm">Add Persona</button>
        </form>
        <div class="stack-list">
          ${personas.length ? personas.map(p => `
            <div class="setting-row">
              <div>
                <strong>${e(p.name)}</strong>
                <div class="muted" style="font-size:12px;">${e(p.segment_type)} · lang: ${e(p.language)}</div>
                <div class="muted" style="font-size:11.5px;">${e((p.journey_stages || []).join(' → '))}</div>
              </div>
            </div>
          `).join('') : '<p class="muted">No personas added yet. Link at least one to validate an Offer.</p>'}
        </div>
      </section>
    </div>

    <div class="grid-2" style="gap:16px; margin-bottom:16px;">
      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>3. Campaign QR Attribution (Offline ROI)</h3>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:12px;">
          <select id="ecoQrCampaignSelect" style="flex:1; min-width:180px;">
            ${campaigns.length ? campaigns.map(c => `<option value="${e(c.id)}">${e(c.name)}</option>`).join('') : '<option value="">No campaigns yet</option>'}
          </select>
          <button type="button" class="btn btn-primary btn-sm" data-action="eco-campaign-qr">Generate QR</button>
        </div>
        ${attr ? `
          <div style="display:flex; gap:14px; align-items:center; padding:12px; border:1px solid var(--border-subtle); border-radius:10px;">
            <div style="width:92px; height:92px; background:#fff; padding:4px; border-radius:8px; flex-shrink:0;">${attr.qr_svg}</div>
            <div>
              <div><strong>Code:</strong> <code>${e(attr.attribution_code)}</code></div>
              <div class="muted" style="font-size:12px; word-break:break-all;">${e(attr.tracking_url)}</div>
            </div>
          </div>
        ` : '<p class="muted">Select a campaign and click Generate QR for Mela / Stall offline attribution.</p>'}
      </section>

      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>4. Consent-Gated Field Lead Capture</h3>
          <span class="tag">${fieldLeads.length} captured</span>
        </div>
        <form id="ecoFieldForm" class="form-stack">
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <input type="text" name="full_name" placeholder="Full Name" required />
            <input type="text" name="phone_or_email" placeholder="Phone or Email" required />
            <input type="text" name="attribution_code" value="${e(attr?.attribution_code || '')}" placeholder="Attribution Code (YUJ-...)" />
            <select name="source_channel">
              <option value="mela">Mela / Event</option>
              <option value="rehri_stall">Rehri Stall</option>
              <option value="door_to_door">Door-to-Door</option>
              <option value="qr_scan">QR Scan</option>
              <option value="digital">Digital</option>
            </select>
          </div>
          <label class="checkbox-line" style="font-size:12.5px;">
            <input type="checkbox" name="consent_granted" value="true" required />
            <span>Explicit user consent granted for YUJ outreach (Mandatory — Step 15)</span>
          </label>
          <button type="submit" class="btn btn-primary btn-sm">Capture Field Lead</button>
        </form>
      </section>
    </div>

    <section class="card" style="padding:18px 20px;">
      <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <h3>5. Step 6 Append-Only Event Bus Log</h3>
        <span class="tag">${events.length} events</span>
      </div>
      ${events.length ? `
        <div style="overflow-x:auto;">
          <table style="width:100%; border-collapse:collapse; font-size:13px;">
            <thead>
              <tr>
                <th style="text-align:left; padding:8px;">Event Type</th>
                <th style="text-align:left; padding:8px;">Domain</th>
                <th style="text-align:left; padding:8px;">Status</th>
                <th style="text-align:left; padding:8px;">Idempotency Key</th>
                <th style="text-align:left; padding:8px;">Created</th>
              </tr>
            </thead>
            <tbody>
              ${events.map(ev => `
                <tr>
                  <td style="padding:8px;"><code>${e(ev.event_type)}</code></td>
                  <td style="padding:8px;">${e(ev.source_domain)}</td>
                  <td style="padding:8px;"><span class="tag ${ev.status === 'dispatched' ? 'good' : ''}">${e(ev.status)}</span></td>
                  <td style="padding:8px;" class="muted">${e(ev.idempotency_key)}</td>
                  <td style="padding:8px;" class="muted">${e(timeLabel(ev.created_at))}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      ` : '<p class="muted">No events recorded yet. Validate an offer or capture a field lead to emit events.</p>'}
    </section>

    <div class="grid-2" style="gap:16px; margin-top:16px;">
      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>6. Step 9 &amp; 10: CRM &amp; Sales Pro Handoff</h3>
          <span class="tag">${(state.phase2Crm || []).length} records · ${(state.phase2Handoffs || []).length} handoffs</span>
        </div>
        <form id="p2CrmForm" class="form-stack" style="margin-bottom:12px;">
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <input type="text" name="full_name" placeholder="Lead / Partner Name" required />
            <input type="text" name="phone_or_email" placeholder="Phone or Email" required />
            <select name="account_type">
              <option value="b2c">B2C Consumer</option>
              <option value="b2b">B2B Partner (Retailer/Distributor)</option>
              <option value="startup_mentor">Startup / Mentor</option>
            </select>
            <input type="number" name="lead_score" value="75" min="0" max="100" placeholder="Score (0-100)" />
          </div>
          <button type="submit" class="btn btn-primary btn-sm">Add CRM Record</button>
        </form>
        <div class="stack-list">
          ${(state.phase2Crm || []).length ? state.phase2Crm.map(r => `
            <div class="setting-row">
              <div>
                <strong>${e(r.full_name)}</strong>
                <div class="muted" style="font-size:12px;">${e(r.account_type)} · stage: ${e(r.stage)} · score: ${e(r.lead_score)}</div>
              </div>
              <button type="button" class="btn btn-sm btn-subtle" data-action="p2-handoff" data-id="${e(r.id)}">Handoff to Sales Pro</button>
            </div>
          `).join('') : '<p class="muted">No CRM records yet.</p>'}
        </div>
      </section>

      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>7. Step 11: Entity Lifecycle Engine</h3>
          <span class="tag">${(state.phase2Lifecycle || []).length} entities</span>
        </div>
        <form id="p2LifecycleForm" class="form-stack" style="margin-bottom:12px;">
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <input type="text" name="name" placeholder="Batch / Startup / Product Name" required />
            <select name="template_type">
              <option value="gurukul_batch">Gurukul Batch</option>
              <option value="startup_venture">Startup Venture</option>
              <option value="product_stock">Product Stock Ledger</option>
            </select>
            <input type="number" name="capacity_limit" value="30" min="1" placeholder="Capacity / Limit" />
            <input type="number" name="current_count" value="0" min="0" placeholder="Initial Count / Stock" />
          </div>
          <button type="submit" class="btn btn-primary btn-sm">Create Lifecycle Entity</button>
        </form>
        <div class="stack-list">
          ${(state.phase2Lifecycle || []).length ? state.phase2Lifecycle.map(ent => `
            <div class="setting-row">
              <div>
                <strong>${e(ent.name)}</strong>
                <div class="muted" style="font-size:12px;">${e(ent.template_type)} · stage: ${e(ent.stage)} · count: ${e(ent.current_count)}${ent.capacity_limit ? '/' + e(ent.capacity_limit) : ''}</div>
              </div>
              <div style="display:flex; gap:6px; align-items:center;">
                ${ent.ads_paused ? '<span class="tag warn">Ads Paused</span>' : ''}
                ${ent.template_type === 'gurukul_batch' ? `<button type="button" class="btn btn-sm btn-subtle" data-action="p2-enroll" data-id="${e(ent.id)}">+1 Seat</button>` : ''}
              </div>
            </div>
          `).join('') : '<p class="muted">No lifecycle entities yet.</p>'}
        </div>
      </section>
    </div>

    <div class="grid-2" style="gap:16px; margin-top:16px;">
      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>8. Step 8: AI Chatbot &amp; Store Locator</h3>
          <span class="tag">${(state.phase3Chats || []).length} turns</span>
        </div>
        <form id="p3ChatbotForm" class="form-stack" style="margin-bottom:12px;">
          <div style="display:grid; grid-template-columns:1fr 140px; gap:8px;">
            <input type="text" name="message_text" placeholder="Ask e.g. 'Where is nearest dealer in Delhi?' or 'Counselling help'" required />
            <select name="channel">
              <option value="whatsapp">WhatsApp</option>
              <option value="instagram_dm">Instagram DM</option>
              <option value="web">Web</option>
            </select>
          </div>
          <button type="submit" class="btn btn-primary btn-sm">Simulate Inbound Message</button>
        </form>
        <div class="stack-list">
          ${(state.phase3Chats || []).slice(0, 5).map(c => `
            <div class="setting-row">
              <div>
                <strong>${e(c.detected_intent)} (${Math.round((c.confidence_score || 0) * 100)}%)</strong>
                <div class="muted" style="font-size:12px;">User: ${e(c.message_text)}</div>
                <div style="font-size:12.5px; margin-top:4px;">Bot (${e(c.model_used)}): ${e(c.reply_text)}</div>
              </div>
              ${c.handoff_required ? '<span class="tag warn">Human Handoff</span>' : '<span class="tag good">Auto-Replied</span>'}
            </div>
          `).join('') || '<p class="muted">No chatbot messages yet.</p>'}
        </div>
      </section>

      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>9. Step 13 &amp; Guardrails: Role Dashboards &amp; Cost Budget</h3>
          ${state.phase3Budget ? `<span class="tag ${state.phase3Budget.hard_limit_fallback_active ? 'warn' : 'good'}">${e(state.phase3Budget.active_model)}</span>` : ''}
        </div>
        <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:12px;">
          ${['marketing', 'sales', 'gurukul_ops', 'startup_studio', 'field_team'].map(rv => `
            <button type="button" class="btn btn-sm ${state.phase3RoleView === rv ? 'btn-primary' : 'btn-subtle'}" data-action="p3-role-tab" data-role="${rv}">${e(rv.replace('_', ' '))}</button>
          `).join('')}
        </div>
        ${state.phase3Dashboard ? (() => {
          const rv = state.phase3RoleView || 'marketing';
          const block = state.phase3Dashboard[rv] || {};
          return `
            <div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(130px,1fr)); gap:8px; margin-bottom:12px;">
              ${Object.entries(block).map(([k, v]) => `
                <div class="stat-card"><span class="muted">${e(k.replaceAll('_', ' '))}</span><strong>${e(v)}</strong></div>
              `).join('')}
            </div>
          `;
        })() : ''}
        ${state.phase3Budget ? `
          <div class="setting-row">
            <div>
              <strong>Monthly AI/API Budget</strong>
              <div class="muted" style="font-size:12px;">Spent ₹${e(state.phase3Budget.spent_inr)} / ₹${e(state.phase3Budget.monthly_budget_inr)} (${e(state.phase3Budget.utilization_pct)}%)</div>
            </div>
            <span class="tag ${state.phase3Budget.soft_alert_triggered ? 'warn' : 'good'}">${state.phase3Budget.hard_limit_fallback_active ? 'Fallback Active' : (state.phase3Budget.soft_alert_triggered ? '80%+ Alert' : 'Healthy')}</span>
          </div>
        ` : ''}
      </section>
    </div>

    <div class="grid-2" style="gap:16px; margin-top:16px;">
      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>10. Step 9: Field Tasks &amp; Overdue Escalation</h3>
          <button type="button" class="btn btn-sm btn-subtle" data-action="p2-escalate-tasks">Escalate Overdue</button>
        </div>
        <form id="p2FieldTaskForm" class="form-stack" style="margin-bottom:12px;">
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <input type="text" name="title" placeholder="Task title (e.g. Visit Jaipur Dealer)" required />
            <input type="text" name="assigned_to" value="field-team" placeholder="Assigned To" />
          </div>
          <button type="submit" class="btn btn-primary btn-sm">Assign Field Task</button>
        </form>
        <div class="stack-list">
          ${(state.phase2Tasks || []).length ? state.phase2Tasks.slice(0, 6).map(t => `
            <div class="setting-row">
              <div>
                <strong>${e(t.title)}</strong>
                <div class="muted" style="font-size:12px;">${e(t.assigned_to)} · status: ${e(t.status)}</div>
              </div>
              <div style="display:flex; gap:6px; align-items:center;">
                <span class="tag ${t.status === 'escalated' ? 'bad' : (t.status === 'completed' ? 'good' : '')}">${e(t.status)}</span>
                ${t.status !== 'completed' ? `<button type="button" class="btn btn-sm btn-subtle" data-action="p2-complete-task" data-id="${e(t.id)}">Complete</button>` : ''}
              </div>
            </div>
          `).join('') : '<p class="muted">No field tasks yet.</p>'}
        </div>
      </section>

      <section class="card" style="padding:18px 20px;">
        <div class="panel-head" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h3>11. Step 10 &amp; 12: D2C Orders &amp; A/B Significance</h3>
        </div>
        <form id="p2D2cOrderForm" class="form-stack" style="margin-bottom:14px;">
          <div style="display:grid; grid-template-columns:1fr 90px 100px; gap:8px;">
            <select name="lifecycle_entity_id">
              <option value="">Select Product Stock (Optional)</option>
              ${(state.phase2Lifecycle || []).filter(l => l.template_type === 'product_stock').map(l => `<option value="${e(l.id)}">${e(l.name)} (${e(l.current_count)} left)</option>`).join('')}
            </select>
            <input type="number" name="quantity" value="1" min="1" placeholder="Qty" />
            <input type="number" name="amount_inr" value="499" min="0" placeholder="₹ INR" />
          </div>
          <button type="submit" class="btn btn-primary btn-sm">Record D2C Order</button>
        </form>
        <form id="p3AbForm" class="form-stack" style="border-top:1px solid var(--border-subtle); padding-top:12px;">
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <input type="number" name="variant_a_views" value="1000" min="1" placeholder="A Views" />
            <input type="number" name="variant_a_conversions" value="120" min="0" placeholder="A Conv" />
            <input type="number" name="variant_b_views" value="1000" min="1" placeholder="B Views" />
            <input type="number" name="variant_b_conversions" value="65" min="0" placeholder="B Conv" />
          </div>
          <button type="submit" class="btn btn-subtle btn-sm">Calculate A/B Significance</button>
          ${state.phase3AbResult ? `<div class="notice info" style="margin-top:8px;">Winner: <strong>${e(state.phase3AbResult.winner)}</strong> · p-value: <code>${e(state.phase3AbResult.p_value)}</code> (${state.phase3AbResult.is_significant ? 'Statistically Significant' : 'Not Significant'})</div>` : ''}
        </form>
      </section>
    </div>
  `;
}

function renderOperations() {
  const alerts = state.ops.alerts || [];
  const prod = state.ops.production || {};
  const outbox = state.ops.outbox || {};

  const stages = [
    { title: 'Campaigns & Strategy', desc: 'Active business objectives & brand parameters', ready: state.campaigns.length > 0 },
    { title: 'Social Studio API v0.6', desc: isDemo() ? 'Isolated demo adapter' : (env.socialConfigured ? 'Authenticated gateway proxy' : 'Not configured'), ready: env.socialConfigured },
    { title: 'Engine15 Renderer Adapter', desc: isDemo() ? 'Sample render loaded · deterministic mode' : (env.rendererConfigured ? 'Renderer adapter live' : 'Not configured'), ready: env.rendererConfigured },
    { title: 'Diffusion Engine', desc: 'Not enabled in current Engine15 adapter', ready: false },
    { title: 'Multi-Variant Optimizer', desc: 'Planned capability · architectural concept', ready: false },
    { title: 'Human Approval Gate', desc: 'Strict operational constraint enforced in code', ready: true },
    { title: 'Event Bus v0.3.6', desc: 'External event delivery bus', ready: null },
    { title: 'Meta Publishing Pipeline', desc: isDemo() ? 'Simulated local dispatches' : `${state.accounts.filter(a => a.ready).length} accounts ready`, ready: !isDemo() && state.accounts.some(a => a.ready) }
  ];

  return pageHead(
    'OPERATIONAL OBSERVABILITY',
    'Know what is running.',
    'Real-time health telemetry across the Social Studio gateway, Engine15 adapter, and publishing outbox.',
    `
      <button class="btn btn-subtle" data-action="refresh">${icon('refresh')} Recheck Health</button>
    `
  ) + `
    <!-- Top Operations Stat Cards -->
    <div class="stats-grid">
      ${[
        ['Pending Approvals', state.ops.awaiting_approval ?? state.content.filter(c => c.status === 'draft').length, 'check'],
        ['Renderer Imports', state.ops.creative_imports ?? 0, 'image'],
        ['Publishing Exceptions', state.jobs.filter(x => ['dead', 'failed', 'uncertain'].includes(x.status)).length, 'alert'],
        ['Outbox Backlog', sumNumbers(Object.entries(outbox).filter(([k]) => ['pending', 'retry', 'dead'].includes(k)).map(([, v]) => v)), 'network']
      ].map(x => `
        <div class="stat-card">
          <div class="stat-top">
            <span class="stat-label">${e(x[0])}</span>
            <span class="stat-icon">${icon(x[2])}</span>
          </div>
          <div class="stat-number">${formatNumber(x[1])}</div>
          <div class="stat-sub">${isDemo() ? 'Seeded demo counter' : 'Gateway operational response'}</div>
        </div>
      `).join('')}
    </div>

    <!-- Health Telemetry Matrix -->
    <div class="section-grid" style="display:grid; grid-template-columns:minmax(0,1.3fr) minmax(320px,1fr); gap:24px;">
      <section class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>Service Boundaries & Readiness</h2>
            <p>Monitored operational status of all platform adapters</p>
          </div>
        </div>
        <div class="health-items">
          ${stages.map(s => `
            <div class="health-item">
              <span class="health-icon">${icon(s.ready ? 'circleCheck' : s.ready === null ? 'info' : 'network')}</span>
              <div style="min-width:0; flex:1;">
                <strong>${e(s.title)}</strong>
                <small>${e(s.desc)}</small>
              </div>
              <span class="tag ${s.ready ? 'good' : s.ready === null ? '' : 'warn'}">
                ${s.ready ? 'Operational' : s.ready === null ? 'External' : s.title.includes('Diffusion') || s.title.includes('Variant') ? 'Planned' : 'Not Connected'}
              </span>
            </div>
          `).join('')}
        </div>
      </section>

      <!-- Exceptions & Request Counters -->
      <section class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>Exceptions & Alerts Feed</h2>
            <p>Failures require explicit operator reconciliation</p>
          </div>
        </div>
        ${alerts.length ? alerts.map(a => `
          <div class="queue-row">
            <div class="queue-thumb red">${icon('alert')}</div>
            <div class="queue-main">
              <strong>${e(a.kind.replaceAll('_', ' '))}</strong>
              <small>${e(a.brand || 'Pipeline')} · ${e(String(a.count || 1))} affected</small>
            </div>
            <span class="tag danger">Attention</span>
          </div>
        `).join('') : '<div class="queue-empty">Zero critical operational alerts reported by the gateway.</div>'}

        <div class="notice info" style="margin-top:20px;">
          ${icon('shield')} Ambiguous renderer and Meta dispatch outcomes require deliberate reconciliation. Blind retries are strictly forbidden.
        </div>

        <div style="margin-top:24px;">
          <h3 style="font-size:14px; font-weight:750; margin:0 0 10px; color:var(--text-muted); text-transform:uppercase; letter-spacing:0.06em;">Creative Request States</h3>
          ${Object.entries(prod).length ? Object.entries(prod).map(([k, v]) => `
            <div class="setting-row">
              <span>${e(k.replaceAll('_', ' '))}</span>
              <strong>${formatNumber(v)}</strong>
            </div>
          `).join('') : '<div class="muted">No production counters returned.</div>'}
        </div>
      </section>
    </div>

    <section class="panel panel-pad" style="margin-top:24px;">
      <div class="panel-head">
        <div>
          <h2>Circuit Breakers &amp; Dead Letter Queue (DLQ)</h2>
          <p>Engineering Standard #3: Upstream failure isolation and manual DLQ event replay</p>
        </div>
        <span class="tag">${(state.ecosystemDlq || []).length} DLQ events</span>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1.5fr; gap:16px;">
        <div>
          <h3 style="font-size:13px; color:var(--text-muted); text-transform:uppercase; margin:0 0 8px;">Circuit States</h3>
          ${(state.ecosystemCircuits || []).length ? state.ecosystemCircuits.map(c => `
            <div class="setting-row">
              <strong>${e(c.target)}</strong>
              <span class="tag ${c.state === 'open' ? 'bad' : 'good'}">${e(c.state)} (${e(c.failures)} fails)</span>
            </div>
          `).join('') : '<div class="muted">All circuits healthy (closed).</div>'}
        </div>
        <div>
          <h3 style="font-size:13px; color:var(--text-muted); text-transform:uppercase; margin:0 0 8px;">Dead Letter Events</h3>
          ${(state.ecosystemDlq || []).length ? state.ecosystemDlq.map(ev => `
            <div class="setting-row">
              <div>
                <strong><code>${e(ev.event_type)}</code> (${e(ev.source_domain)})</strong>
                <div class="muted" style="font-size:12px;">${e(ev.last_error || 'Failed dispatch')}</div>
              </div>
              <button type="button" class="btn btn-sm btn-subtle" data-action="eco-dlq-replay" data-id="${e(ev.id)}">Replay</button>
            </div>
          `).join('') : '<div class="muted">Dead Letter Queue is empty.</div>'}
        </div>
      </div>
    </section>

    ${(() => {
      const ad = state.auditData || {};
      const mon = ad.monitoring || {};
      const logs = ad.audit_logs || [];
      const accHist = ad.account_history || [];
      const pubHist = ad.publishing_history || [];
      return `
        <section class="panel panel-pad" style="margin-top:24px;">
          <div class="panel-head">
            <div>
              <h2>Workspace Audit Logs, History &amp; Administrative Monitoring</h2>
              <p>Immutable tenant-scoped event ledger, OAuth account connection history, and publishing telemetry</p>
            </div>
            <button type="button" class="btn btn-sm btn-subtle" data-action="export-workspace-data">${icon('upload')} Export Redacted Audit &amp; Data</button>
          </div>
          <div class="stats-grid" style="margin-bottom:18px;">
            <div class="stat-card"><div class="stat-label">Accounts Tracked</div><div class="stat-number">${formatNumber(mon.accounts_total ?? state.accounts.length)}</div></div>
            <div class="stat-card"><div class="stat-label">Needing Reauth</div><div class="stat-number">${formatNumber(mon.accounts_needing_reauth ?? 0)}</div></div>
            <div class="stat-card"><div class="stat-label">Failed / Uncertain Jobs</div><div class="stat-number">${formatNumber(mon.failed_or_uncertain_jobs ?? 0)}</div></div>
            <div class="stat-card"><div class="stat-label">Audit Events Logged</div><div class="stat-number">${formatNumber(logs.length)}</div></div>
          </div>
          <div class="section-grid" style="display:grid; grid-template-columns:1.2fr 1fr; gap:20px;">
            <div class="table-wrap">
              <table class="saas-audit-table">
                <thead><tr><th>Action</th><th>Actor</th><th>Resource</th><th>Time</th></tr></thead>
                <tbody>
                  ${logs.slice(0, 12).map(row => `
                    <tr>
                      <td><b>${e(row.action)}</b></td>
                      <td>${e(row.user_email || row.actor_type || 'system')}</td>
                      <td class="muted">${e(row.resource_type)} ${e(row.resource_id || '')}</td>
                      <td class="muted">${e(dateLabel(row.created_at))}</td>
                    </tr>
                  `).join('') || '<tr><td colspan="4" class="muted">No audit events recorded yet or insufficient role (ADMIN/OWNER required).</td></tr>'}
                </tbody>
              </table>
            </div>
            <div class="card-list">
              <div class="panel panel-pad" style="background:var(--bg-surface-elevated);">
                <h3 style="margin:0 0 10px; font-size:14px;">Account Connection History (${accHist.length})</h3>
                ${accHist.slice(0, 5).map(h => `
                  <div class="setting-row"><span>${e(h.action)}</span><small class="muted">${e(dateLabel(h.created_at))}</small></div>
                `).join('') || '<div class="muted">No OAuth connection history events yet.</div>'}
              </div>
              <div class="panel panel-pad" style="background:var(--bg-surface-elevated);">
                <h3 style="margin:0 0 10px; font-size:14px;">Publishing History (${pubHist.length})</h3>
                ${pubHist.slice(0, 5).map(p => `
                  <div class="setting-row"><span>${e(p.job_id)}</span><span class="tag ${p.status === 'PUBLISHED' ? 'good' : p.status === 'FAILED' ? 'danger' : ''}">${e(p.status)}</span></div>
                `).join('') || '<div class="muted">No publish dispatches recorded yet.</div>'}
              </div>
            </div>
          </div>
        </section>
      `;
    })()}
  `;
}

// --------------------------------------------------------------------------
// 16. SCREEN 9: CONNECTIONS & SETTINGS
// --------------------------------------------------------------------------
function renderSettings() {
  const isDark = ((typeof document !== 'undefined' && document.documentElement?.getAttribute?.('data-theme')) || state.theme || 'dark') === 'dark';

  return pageHead(
    'SYSTEM INTEGRATIONS',
    'Connections & Security Boundaries.',
    'Server-side credentials, social accounts, and console deployment controls.',
    `
      <button class="btn btn-subtle" data-action="refresh">${icon('refresh')} Recheck Connections</button>
    `
  ) + `
    <div class="section-grid" style="display:grid; grid-template-columns:1fr 1fr; gap:24px;">
      <!-- Upstream Service Boundaries -->
      <section class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>Service Boundaries & Security</h2>
            <p>Zero-exposure architectural boundaries</p>
          </div>
        </div>
        <div class="card-list">
          ${[
            ['Social Studio v0.6 Gateway', 'Campaigns, reviews, scheduling, Meta dispatch', env.socialConfigured],
            ['Engine15 Renderer Adapter', 'Deterministic archetype canvas composition', env.rendererConfigured],
            ['Event Bus v0.3.6', 'Cross-domain messaging architecture', null],
            ['Diffusion Backend', 'Future GPU asset generation adapter', false],
            ['Multi-Variant Engine', 'Future automated variant optimization', false]
          ].map(s => `
            <div class="setting-row">
              <div>
                <strong>${s[0]}</strong>
                <small>${s[1]}</small>
              </div>
              <span class="tag ${s[2] === true ? 'good' : s[2] === null ? '' : 'warn'}">
                ${s[2] === true ? 'Configured' : s[2] === null ? 'External' : 'Not Connected'}
              </span>
            </div>
          `).join('')}
        </div>
        <div class="notice info" style="margin-top:20px;">
          ${icon('lock')}
          <div>
            <b>Credential Protection:</b> Live mode uses HttpOnly, SameSite=Strict session cookies. Meta and Renderer keys reside exclusively on the server gateway.
          </div>
        </div>
      </section>

      <!-- Connected Social Accounts -->
      <section class="panel panel-pad">
        <div class="panel-head">
          <div>
            <h2>Connected Brand Channels</h2>
            <p>Connect official Instagram, Facebook Pages, LinkedIn &amp; YouTube accounts without storing passwords</p>
          </div>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px;">
          ${[
            ['instagram', 'Connect Instagram', 'instagram'],
            ['facebook', 'Connect Facebook Page', 'facebook'],
            ['linkedin', 'Connect LinkedIn', 'linkedin'],
            ['youtube', 'Connect YouTube', 'youtube']
          ].map(([plat, lbl, ic]) => `
            <button type="button" class="btn btn-sm btn-subtle" data-action="connect-social-oauth" data-platform="${plat}">
              ${icon(ic)} ${lbl}
            </button>
          `).join('')}
        </div>
        <div class="notice info" style="margin-bottom:14px; font-size:12.5px; display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
          <span><b>Adding a 2nd account?</b> Multiple Instagram, Facebook &amp; YouTube accounts are supported. Switch logins in your browser or copy the OAuth link into an Incognito window.</span>
          <button type="button" class="btn btn-sm btn-subtle" data-action="copy-oauth-switch-link" data-platform="instagram">Copy IG Incognito Link</button>
        </div>
        <div class="card-list">
          ${state.accounts.length ? state.accounts.map(a => `
            <div class="setting-row" style="gap:10px; flex-wrap:wrap;">
              <div>
                <strong>${e(a.label)}</strong>
                <small>${e(brandName(a.brand))} · ${e(a.platform)} · Health: <b>${e(a.health_status || (a.ready ? 'healthy' : 'unknown'))}</b></small>
              </div>
              <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
                ${!isDemo() ? `
                  <select class="account-brand-select" data-account-id="${e(a.id)}" aria-label="Assign brand to ${e(a.label)}" style="font-size:12px; padding:4px 8px; border-radius:6px;">
                    ${getKnownBrands().map(b => {
                      const { brand } = getBrandProfileFields(b);
                      const isSel = a.brand === brand.id || a.brand_id === brand.id || a.brand === b;
                      return `<option value="${e(brand.id)}" ${isSel ? 'selected' : ''}>${e(brand.name)}</option>`;
                    }).join('')}
                  </select>
                ` : ''}
                <span class="tag ${a.ready ? 'good' : 'warn'}">${a.ready ? 'Ready to Publish' : 'Needs Config'}</span>
                ${!isDemo() ? `
                  <button type="button" class="btn btn-sm btn-subtle" data-action="check-account-health" data-id="${e(a.id)}">Health</button>
                  <button type="button" class="btn btn-sm btn-subtle" data-action="refresh-account-token" data-id="${e(a.id)}">Refresh</button>
                ` : ''}
              </div>
            </div>
          `).join('') : '<div class="queue-empty">No social accounts detected on gateway.</div>'}
        </div>
      </section>
    </div>

    <!-- Brand Intelligence Profiles (Strict Per-Brand Isolation) -->
    <section class="panel panel-pad" style="margin-top:24px;">
      <div class="panel-head">
        <div>
          <h2>Brand Intelligence Profiles</h2>
          <p>Each brand maintains an isolated voice, audience, pillars, color palette, language &amp; restriction boundary</p>
        </div>
        <button type="button" class="btn btn-sm btn-primary" data-action="new-brand">${icon('plus')} New Brand</button>
      </div>
      <div class="media-card-grid">
        ${(state.brands?.length ? state.brands : getKnownBrands().map(getBrandRecord)).map(b => {
          const p = b.profile || {};
          return `
            <article class="panel panel-pad" style="background:var(--bg-surface-elevated); display:flex; flex-direction:column; gap:8px;">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                <b style="font-size:16px;">${e(b.name)}</b>
                <span class="tag ${p.configured ? 'good' : 'warn'}">${p.configured ? 'Profile Active' : 'Needs Setup'}</span>
              </div>
              <div class="muted" style="font-size:13px;">${e(p.industry || 'Industry unset')} · Lang: <b>${e((p.preferred_language || 'en').toUpperCase())}</b></div>
              <div style="font-size:12.5px; color:var(--text-muted);"><b>Voice:</b> ${e(p.brand_voice || 'Not configured')}</div>
              <div class="intel-swatch-row">
                ${(p.brand_colors || []).map(hex => `<span class="intel-swatch"><span class="intel-swatch-dot" style="background:${e(hex)};"></span>${e(hex)}</span>`).join('')}
              </div>
              <div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:4px;">
                ${(p.content_pillars || []).slice(0, 3).map(pl => `<span class="tag">${e(pl)}</span>`).join('')}
              </div>
              <button type="button" class="btn btn-sm btn-subtle" style="margin-top:auto;" data-action="edit-brand-profile" data-id="${e(b.id)}">
                ${icon('sliders')} Configure Brand Profile
              </button>
            </article>
          `;
        }).join('')}
      </div>
    </section>

    <!-- Appearance & Preferences -->
    <section class="panel panel-pad" style="margin-top:24px;">
      <div class="panel-head">
        <div>
          <h2>Appearance & Workspace Theme</h2>
          <p>Customize the visual interface</p>
        </div>
      </div>
      <div class="setting-row">
        <div>
          <strong>Interface Theme</strong>
          <small>Select dark forest-green or light cream mode</small>
        </div>
        <div style="display:flex; gap:8px;">
          <button type="button" class="btn btn-sm ${isDark ? 'btn-primary' : 'btn-subtle'}" data-action="toggle-theme">
            ${isDark ? icon('moon') : icon('sun')} ${isDark ? 'Dark Mode (Active)' : 'Light Mode (Active)'}
          </button>
        </div>
      </div>
    </section>

    <!-- Deployment Mode Details -->
    <section class="panel panel-pad" style="margin-top:24px;">
      <div class="panel-head">
        <div>
          <h2>Deployment Workspace Mode</h2>
          <p>Runtime isolation and credential governance</p>
        </div>
        ${tag(env.mode === 'live' ? 'Connected Mode' : 'Preview Mode')}
      </div>
      <div class="form-row">
        <div>
          <div class="muted">Active Mode</div>
          <div class="code-field">${isDemo() ? 'LOCAL PREVIEW — OFFLINE SIMULATION' : 'LIVE CONNECTED — AUTHENTICATED GATEWAY'}</div>
        </div>
        <div>
          <div class="muted">Renderer Policy</div>
          <div class="code-field">Human Approval Enforced · diffusion_enabled=false</div>
        </div>
      </div>
      <div style="margin-top:20px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
        <span class="muted" style="font-size:14px;">
          To connect to live services, set <code>SOCIAL_BASE_URL</code> and <code>SOCIAL_ADMIN_KEY</code> on your FastAPI gateway.
        </span>
        ${isDemo() ? `
          <button class="btn btn-subtle" data-action="reset-demo">${icon('refresh')} Reset Preview Data</button>
        ` : `
          <button class="btn btn-danger" data-action="logout">${icon('logout')} Sign Out of Console</button>
        `}
      </div>
    </section>

    <!-- Commercial Privacy, Redacted Export & Deletion -->
    <section class="panel panel-pad" style="margin-top:24px;">
      <div class="panel-head">
        <div>
          <h2>Privacy Controls, Data Export &amp; Account Lifecycle</h2>
          <p>Download strictly redacted tenant JSON archives, tune privacy retention, or delete workspaces and accounts</p>
        </div>
        <button type="button" class="btn btn-sm btn-subtle" data-action="export-workspace-data">${icon('upload')} Download Data Export (JSON)</button>
      </div>
      <div class="section-grid" style="display:grid; grid-template-columns:1fr 1fr; gap:20px;">
        <form id="privacySettingsForm" class="form-stack">
          <label class="checkbox-line"><input type="checkbox" name="allow_client_review_links" ${state.privacySettings?.allow_client_review_links !== false ? 'checked' : ''} /><span>Allow tokenized client review portals for this workspace</span></label>
          <label class="checkbox-line"><input type="checkbox" name="redact_emails_in_exports" ${state.privacySettings?.redact_emails_in_exports ? 'checked' : ''} /><span>Redact member emails in workspace archive exports</span></label>
          <label class="form-label" for="privRetention">Audit Retention (Days, min 30) <input id="privRetention" name="retention_days" type="number" min="30" max="3650" value="${e(String(state.privacySettings?.retention_days || 365))}" /></label>
          <button type="submit" class="btn btn-primary btn-sm">Save Privacy Policy</button>
        </form>
        <div class="panel panel-pad" style="background:var(--bg-surface-elevated); display:flex; flex-direction:column; gap:10px;">
          <strong style="color:var(--status-danger);">Danger Zone — Workspace &amp; Account Deletion</strong>
          <small class="muted">Deleting a workspace permanently removes its brands, drafts, and schedules. Account deletion revokes active sessions cleanly.</small>
          <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:auto;">
            <button type="button" class="btn btn-sm btn-danger" data-action="delete-active-workspace">Delete Active Workspace</button>
            <button type="button" class="btn btn-sm btn-danger" data-action="open-delete-account">Delete My Account</button>
          </div>
        </div>
      </div>
    </section>
  `;
}

// --------------------------------------------------------------------------
// 17. NAVIGATION, DIALOGS, MODALS & TOASTS
// --------------------------------------------------------------------------
function navigate(page) {
  state.page = page === 'saas' ? 'overview' : page;
  state.calendarEntries = null;
  $('sidebar')?.classList.remove('open');
  render();
  if (typeof window !== 'undefined' && window.scrollTo) {
    window.scrollTo({ top: 0, behavior: 'instant' });
  }
  if (page === 'calendar' && !isDemo()) {
    loadCalendar();
  }
  if (!isDemo()) {
    hydratePageModule(page).then(updated => {
      if (updated && state.page === page) render();
    });
  }
}

async function hydratePageModule(page, force = false) {
  if (isDemo()) return false;
  state._tabHydratedAt = state._tabHydratedAt || {};
  const now = Date.now();
  const group = (page === 'intelligence' || page === 'planner' || page === 'creative') ? 'intelligence'
    : (page === 'ecosystem') ? 'ecosystem'
    : (page === 'operations') ? 'operations'
    : (page === 'settings') ? 'settings'
    : '';
  if (!group) return false;
  if (!force && state._tabHydratedAt[group] && (now - state._tabHydratedAt[group] < 30000)) {
    return false;
  }
  state._tabHydratedAt[group] = now;
  try {
    if (group === 'intelligence') {
      const [learningData, strategiesList] = await Promise.allSettled([
        optionalRead(() => gatewayFetch('/api/v1/intelligence/learning' + (state.learningBrand && state.learningBrand !== 'all' ? `?brand_id=${encodeURIComponent(state.learningBrand)}` : '')), null, 'intelligence/learning'),
        optionalRead(() => gatewayFetch('/api/v1/intelligence/strategies'), [], 'intelligence/strategies'),
      ]);
      if (learningData.status === 'fulfilled' && learningData.value) state.learning = learningData.value;
      if (strategiesList.status === 'fulfilled' && Array.isArray(strategiesList.value)) state.strategies = strategiesList.value;
      return true;
    }
    if (group === 'ecosystem') {
      const [
        ecoOffersRes, ecoPersonasRes, ecoEventsRes, ecoFieldLeadsRes,
        p2CrmRes, p2TasksRes, p2HandoffsRes, p2LifecycleRes,
        p3ChatsRes, p3BudgetRes, p3DashRes, ecoDlqRes, ecoCircuitsRes,
      ] = await Promise.allSettled([
        optionalRead(() => gatewayFetch('/api/v1/ecosystem/offers'), [], 'ecosystem/offers'),
        optionalRead(() => gatewayFetch('/api/v1/ecosystem/personas'), [], 'ecosystem/personas'),
        optionalRead(() => gatewayFetch('/api/v1/ecosystem/events?limit=50'), [], 'ecosystem/events'),
        optionalRead(() => gatewayFetch('/api/v1/ecosystem/field-capture'), [], 'ecosystem/field-capture'),
        optionalRead(() => gatewayFetch('/api/v1/operations-os/crm'), [], 'operations-os/crm'),
        optionalRead(() => gatewayFetch('/api/v1/operations-os/field-tasks'), [], 'operations-os/field-tasks'),
        optionalRead(() => gatewayFetch('/api/v1/operations-os/handoffs/sales-pro'), [], 'operations-os/handoffs'),
        optionalRead(() => gatewayFetch('/api/v1/operations-os/lifecycle'), [], 'operations-os/lifecycle'),
        optionalRead(() => gatewayFetch('/api/v1/phase3/chatbot/conversations'), [], 'phase3/chatbot'),
        optionalRead(() => gatewayFetch('/api/v1/phase3/cost-budget'), null, 'phase3/cost-budget'),
        optionalRead(() => gatewayFetch('/api/v1/phase3/dashboards/marketing'), null, 'phase3/dashboards'),
        optionalRead(() => gatewayFetch('/api/v1/ecosystem/dlq'), [], 'ecosystem/dlq'),
        optionalRead(() => gatewayFetch('/api/v1/ecosystem/circuit-breakers'), { circuits: [] }, 'ecosystem/circuit-breakers'),
      ]);
      if (ecoOffersRes.status === 'fulfilled' && Array.isArray(ecoOffersRes.value)) state.ecosystemOffers = ecoOffersRes.value;
      if (ecoPersonasRes.status === 'fulfilled' && Array.isArray(ecoPersonasRes.value)) state.ecosystemPersonas = ecoPersonasRes.value;
      if (ecoEventsRes.status === 'fulfilled' && Array.isArray(ecoEventsRes.value)) state.ecosystemEvents = ecoEventsRes.value;
      if (ecoFieldLeadsRes.status === 'fulfilled' && Array.isArray(ecoFieldLeadsRes.value)) state.ecosystemFieldLeads = ecoFieldLeadsRes.value;
      if (p2CrmRes.status === 'fulfilled' && Array.isArray(p2CrmRes.value)) state.phase2Crm = p2CrmRes.value;
      if (p2TasksRes.status === 'fulfilled' && Array.isArray(p2TasksRes.value)) state.phase2Tasks = p2TasksRes.value;
      if (p2HandoffsRes.status === 'fulfilled' && Array.isArray(p2HandoffsRes.value)) state.phase2Handoffs = p2HandoffsRes.value;
      if (p2LifecycleRes.status === 'fulfilled' && Array.isArray(p2LifecycleRes.value)) state.phase2Lifecycle = p2LifecycleRes.value;
      if (p3ChatsRes.status === 'fulfilled' && Array.isArray(p3ChatsRes.value)) state.phase3Chats = p3ChatsRes.value;
      if (p3BudgetRes.status === 'fulfilled' && p3BudgetRes.value) state.phase3Budget = p3BudgetRes.value;
      if (p3DashRes.status === 'fulfilled' && p3DashRes.value) state.phase3Dashboard = p3DashRes.value;
      if (ecoDlqRes.status === 'fulfilled' && Array.isArray(ecoDlqRes.value)) state.ecosystemDlq = ecoDlqRes.value;
      if (ecoCircuitsRes.status === 'fulfilled' && Array.isArray(ecoCircuitsRes.value?.circuits)) state.ecosystemCircuits = ecoCircuitsRes.value.circuits;
      return true;
    }
    if (group === 'operations') {
      const [monRes, ecoDlqRes, ecoCircuitsRes, rendererRes] = await Promise.allSettled([
        optionalRead(() => gatewayFetch('/api/v1/admin/monitoring'), null, 'admin/monitoring'),
        optionalRead(() => gatewayFetch('/api/v1/ecosystem/dlq'), [], 'ecosystem/dlq'),
        optionalRead(() => gatewayFetch('/api/v1/ecosystem/circuit-breakers'), { circuits: [] }, 'ecosystem/circuit-breakers'),
        env.rendererConfigured ? optionalRead(() => gatewayFetch('/api/renderer/v1/capabilities'), null, 'renderer/capabilities') : Promise.resolve(null),
      ]);
      if (monRes.status === 'fulfilled' && monRes.value) {
        state.auditData = {
          monitoring: monRes.value.monitoring,
          audit_logs: monRes.value.recent_activity || [],
          account_history: monRes.value.account_history || [],
          publishing_history: monRes.value.publishing_history || []
        };
      }
      if (ecoDlqRes.status === 'fulfilled' && Array.isArray(ecoDlqRes.value)) state.ecosystemDlq = ecoDlqRes.value;
      if (ecoCircuitsRes.status === 'fulfilled' && Array.isArray(ecoCircuitsRes.value?.circuits)) state.ecosystemCircuits = ecoCircuitsRes.value.circuits;
      if (rendererRes.status === 'fulfilled' && rendererRes.value) state.renderer = rendererRes.value;
      return true;
    }
    if (group === 'settings') {
      const [prefRes, privRes] = await Promise.allSettled([
        optionalRead(() => gatewayFetch('/api/v1/notifications/preferences'), null, 'notifications/preferences'),
        optionalRead(() => gatewayFetch('/api/v1/privacy/settings'), null, 'privacy/settings'),
      ]);
      if (prefRes.status === 'fulfilled' && prefRes.value) state.notificationPrefs = prefRes.value;
      if (privRes.status === 'fulfilled' && privRes.value) state.privacySettings = privRes.value;
      return true;
    }
  } catch {}
  return false;
}

async function loadCalendar() {
  if (isDemo()) return;
  let start, end;
  if (state.calendarViewMode === 'month') {
    const y = (state.calendarMonth || new Date()).getFullYear();
    const m = (state.calendarMonth || new Date()).getMonth();
    start = new Date(y, m - 1, 20).toISOString();
    end = new Date(y, m + 2, 10).toISOString();
  } else {
    start = (state.calendarStart || startWeek(new Date())).toISOString();
    end = addDays(state.calendarStart || startWeek(new Date()), 7).toISOString();
  }
  try {
    state.calendarEntries = await service(`/v1/calendar?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`);
    if (state.page === 'calendar') render();
  } catch (ex) {
    toast('Could not load exact calendar window: ' + ex.message, 'error');
  }
}

function toast(message, type = 'good') {
  if (typeof document === 'undefined') return;
  const region = $('toastRegion');
  if (!region) return;
  const normalizedType = type === 'warn' ? 'warning' : type;
  const box = document.createElement('div');
  box.className = 'toast ' + (normalizedType === 'error' ? 'error' : normalizedType === 'warning' ? 'warning' : '');
  box.innerHTML = `
    ${icon(normalizedType === 'error' || normalizedType === 'warning' ? 'alert' : 'circleCheck')}
    <span>${e(message)}</span>
    <button type="button" aria-label="Dismiss notification">×</button>
  `;
  const btn = box.querySelector('button');
  if (btn) btn.onclick = () => box.remove();
  region.prepend(box);
  hydrateIcons(box);
  setTimeout(() => box.remove(), 6000);
}

function openModal(title, body) {
  if (typeof document === 'undefined') return;
  popupReturnFocus = document.activeElement;
  const titleEl = $('modalTitle');
  if (titleEl) titleEl.textContent = title;
  const bodyEl = $('modalBody');
  if (bodyEl) {
    bodyEl.innerHTML = body;
    hydrateIcons(bodyEl);
  }
  const overlay = $('modalOverlay');
  if (overlay) {
    overlay.classList.add('open');
    overlay.setAttribute('aria-hidden', 'false');
  }
  setTimeout(() => {
    const focusable = bodyEl?.querySelector('input, textarea, select, button');
    (focusable || $('modalCloseBtn'))?.focus();
  }, 30);
}

function closeModal() {
  const overlay = $('modalOverlay');
  if (overlay) {
    overlay.classList.remove('open');
    overlay.setAttribute('aria-hidden', 'true');
  }
  const bodyEl = $('modalBody');
  if (bodyEl) bodyEl.innerHTML = '';
  popupReturnFocus?.focus?.();
}

// --------------------------------------------------------------------------
// 18. COMMAND PALETTE (CTRL+K / CMD+K)
// --------------------------------------------------------------------------
function openCommandPalette() {
  const overlay = $('commandPaletteOverlay');
  if (!overlay) return;
  overlay.classList.add('open');
  overlay.setAttribute('aria-hidden', 'false');
  const input = $('commandPaletteInput');
  if (input) {
    input.value = '';
    input.focus();
  }
  renderPaletteResults('');
}

function closeCommandPalette() {
  const overlay = $('commandPaletteOverlay');
  if (!overlay) return;
  overlay.classList.remove('open');
  overlay.setAttribute('aria-hidden', 'true');
}

function renderPaletteResults(query = '') {
  const resultsEl = $('paletteResults');
  if (!resultsEl) return;
  const q = query.toLowerCase().trim();

  const pages = [
    { id: 'overview', title: 'Command Center', icon: 'overview', tag: 'Module' },
    { id: 'campaigns', title: 'Campaigns', icon: 'target', tag: 'Module' },
    { id: 'planner', title: 'Content Planner', icon: 'grid', tag: 'Module' },
    { id: 'creative', title: 'Creative Lab', icon: 'sparkles', tag: 'Module' },
    { id: 'reviews', title: 'Review Queue', icon: 'check', tag: 'Module' },
    { id: 'calendar', title: 'Publishing Calendar', icon: 'calendar', tag: 'Module' },
    { id: 'analytics', title: 'Performance Analytics', icon: 'chart', tag: 'Module' },
    { id: 'operations', title: 'Pipeline Health', icon: 'activity', tag: 'Module' },
    { id: 'settings', title: 'Connections & Settings', icon: 'sliders', tag: 'Module' }
  ].filter(p => !q || p.title.toLowerCase().includes(q));

  const campaigns = state.campaigns.filter(c => !q || c.name.toLowerCase().includes(q)).slice(0, 5);
  const drafts = state.content.filter(c => !q || c.caption.toLowerCase().includes(q)).slice(0, 5);

  resultsEl.innerHTML = `
    <div class="palette-group-label">Navigation & Modules</div>
    ${pages.map(p => `
      <div class="palette-item" data-action="navigate" data-target="${p.id}" tabindex="0">
        ${icon(p.icon)}
        <span>${e(p.title)}</span>
        <span class="palette-item-tag">${p.tag}</span>
      </div>
    `).join('')}

    ${campaigns.length ? `
      <div class="palette-group-label">Active Campaigns</div>
      ${campaigns.map(c => `
        <div class="palette-item" data-action="focus-campaign" data-id="${e(c.id)}" tabindex="0">
          ${icon('target')}
          <span>${e(c.name)}</span>
          <span class="palette-item-tag">${e(c.status)}</span>
        </div>
      `).join('')}
    ` : ''}

    ${drafts.length ? `
      <div class="palette-group-label">Draft Creatives</div>
      ${drafts.map(d => `
        <div class="palette-item" data-action="open-review" data-id="${e(d.id)}" tabindex="0">
          ${icon('image')}
          <span>${e(trunc(d.caption, 48))}</span>
          <span class="palette-item-tag">${e(brandName(d.brand))}</span>
        </div>
      `).join('')}
    ` : ''}

    <div class="palette-group-label">Quick Actions</div>
    <div class="palette-item" data-action="new-campaign" tabindex="0">
      ${icon('plus')}
      <span>Create New Campaign</span>
      <span class="palette-item-tag">Action</span>
    </div>
    <div class="palette-item" data-action="toggle-theme" tabindex="0">
      ${icon('sun')}
      <span>Toggle Dark / Light Theme</span>
      <span class="palette-item-tag">Theme</span>
    </div>
  `;
  hydrateIcons(resultsEl);
}

// --------------------------------------------------------------------------
// 19. MODALS: CAMPAIGNS, CREATIVE, REVIEW, SCHEDULE, UPLOADS
// --------------------------------------------------------------------------
function getKnownBrands() {
  const fromAccounts = state.accounts.map(a => a.brand).filter(Boolean);
  const fromBrands = (state.brands || []).map(b => b.slug || b.id).filter(Boolean);
  const merged = [...new Set([...fromAccounts, ...fromBrands])];
  return merged.length ? merged : ['default'];
}

function optionsForBrands(chosen = []) {
  return getKnownBrands().map(b => `
    <label class="checkbox-line">
      <input type="checkbox" name="brands" value="${e(b)}" ${chosen.includes(b) ? 'checked' : ''} />
      <span>${e(brandName(b))}</span>
    </label>
  `).join('');
}

function newBrandModal() {
  openModal('Create Brand & Intelligence Profile', `
    <form id="newBrandForm" class="form-stack">
      <div class="intel-grid-2">
        <label class="form-label" for="nbName">Brand Name <input id="nbName" name="name" required minlength="2" maxlength="120" placeholder="e.g. YUJ Wellness" /></label>
        <label class="form-label" for="nbIndustry">Industry <input id="nbIndustry" name="industry" maxlength="120" placeholder="e.g. Holistic Nutrition" /></label>
      </div>
      <label class="form-label" for="nbIdentity">Brand Identity &amp; Mission <textarea id="nbIdentity" name="identity_summary" rows="2" placeholder="What the brand stands for and how it serves people..."></textarea></label>
      <label class="form-label" for="nbAudience">Target Audience <textarea id="nbAudience" name="target_audience" rows="2" placeholder="Demographics, needs, pain points..."></textarea></label>
      <div class="intel-grid-2">
        <label class="form-label" for="nbVoice">Brand Voice <input id="nbVoice" name="brand_voice" maxlength="200" placeholder="e.g. Warm, evidence-led, concise" /></label>
        <label class="form-label" for="nbLang">Preferred Language
          <select id="nbLang" name="preferred_language">
            <option value="en">English (en)</option>
            <option value="hi">Hindi (hi)</option>
            <option value="hinglish">Hinglish</option>
            <option value="es">Spanish (es)</option>
            <option value="fr">French (fr)</option>
            <option value="de">German (de)</option>
          </select>
        </label>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-subtle" data-action="close-modal">Cancel</button>
        <button type="submit" class="btn btn-primary">Create Isolated Brand ${icon('arrow')}</button>
      </div>
    </form>
  `);
}

function brandProfileModal(brandId) {
  const { brand, profile } = getBrandProfileFields(brandId);
  openModal(`Brand Intelligence & Governance · ${brand.name}`, `
    <div class="notice info" style="margin-bottom:14px;">
      ${icon('shield')} Every setting below stays strictly isolated to <b>${e(brand.name)}</b> and never leaks into other brands.
    </div>
    <form id="brandProfileForm" data-brand-id="${e(brand.id)}" class="form-stack">
      <div class="intel-grid-2">
        <label class="checkbox-line"><input type="checkbox" name="approval_required" ${brand.approval_required !== false ? 'checked' : ''} /><span>Mandatory human approval before scheduling</span></label>
        <label class="form-label" for="bpCategories">Preferred Categories (comma-separated) <input id="bpCategories" name="preferred_categories" value="${e((brand.preferred_categories || []).join(', '))}" placeholder="educational, promotional, product_announcement" /></label>
      </div>
      <div class="intel-grid-2">
        <label class="form-label" for="bpIndustry">Industry <input id="bpIndustry" name="industry" maxlength="120" value="${e(profile.industry || '')}" placeholder="e.g. Education / Civil Materials" /></label>
        <label class="form-label" for="bpLang">Preferred Language
          <select id="bpLang" name="preferred_language">
            ${[['en', 'English'], ['hi', 'Hindi'], ['hinglish', 'Hinglish'], ['es', 'Spanish'], ['fr', 'French'], ['de', 'German']].map(([k, lbl]) => `
              <option value="${k}" ${(profile.preferred_language || 'en') === k ? 'selected' : ''}>${lbl} (${k})</option>
            `).join('')}
          </select>
        </label>
      </div>
      <label class="form-label" for="bpIdentity">Brand Identity <textarea id="bpIdentity" name="identity_summary" rows="2">${e(profile.identity_summary || '')}</textarea></label>
      <div class="intel-grid-2">
        <label class="form-label" for="bpPositioning">Brand Positioning <input id="bpPositioning" name="positioning" value="${e(profile.positioning || '')}" placeholder="Market niche & differentiation..." /></label>
        <label class="form-label" for="bpGeo">Geographic Market <input id="bpGeo" name="geographic_market" value="${e(profile.geographic_market || '')}" placeholder="e.g. India / APAC" /></label>
      </div>
      <div class="intel-grid-2">
        <label class="form-label" for="bpPersonas">Customer Personas (comma/newline) <textarea id="bpPersonas" name="customer_personas" rows="2">${e((profile.customer_personas || []).join('\n'))}</textarea></label>
        <label class="form-label" for="bpObjectives">Marketing Objectives (comma/newline) <textarea id="bpObjectives" name="marketing_objectives" rows="2">${e((profile.marketing_objectives || []).join('\n'))}</textarea></label>
      </div>
      <label class="form-label" for="bpGuidelines">Brand Guidelines <textarea id="bpGuidelines" name="brand_guidelines" rows="2" placeholder="Formatting, legal disclaimers, visual style standards...">${e(profile.brand_guidelines || '')}</textarea></label>
      <label class="form-label" for="bpUsps">Unique Selling Propositions (one per line) <textarea id="bpUsps" name="unique_selling_propositions" rows="2">${e((profile.unique_selling_propositions || []).join('\n'))}</textarea></label>
      <label class="form-label" for="bpAudience">Target Audience <textarea id="bpAudience" name="target_audience" rows="2">${e(profile.target_audience || '')}</textarea></label>
      <div class="intel-grid-2">
        <label class="form-label" for="bpVoice">Brand Voice <input id="bpVoice" name="brand_voice" maxlength="240" value="${e(profile.brand_voice || '')}" /></label>
        <label class="form-label" for="bpColors">Brand Colors (Hex comma-separated) <input id="bpColors" name="brand_colors" value="${e((profile.brand_colors || []).join(', '))}" placeholder="#1F5E4B, #E68A3E" /></label>
      </div>
      <label class="form-label" for="bpTone">Tone of Communication <textarea id="bpTone" name="tone_guidelines" rows="2">${e(profile.tone_guidelines || '')}</textarea></label>
      <div class="intel-grid-2">
        <label class="form-label" for="bpPillars">Content Pillars (one per line) <textarea id="bpPillars" name="content_pillars" rows="3">${e((profile.content_pillars || []).join('\n'))}</textarea></label>
        <label class="form-label" for="bpProducts">Products &amp; Services (one per line) <textarea id="bpProducts" name="products_services" rows="3">${e((profile.products_services || []).join('\n'))}</textarea></label>
      </div>
      <div class="intel-grid-2">
        <label class="form-label" for="bpCompetitors">Competitors (comma or newline) <textarea id="bpCompetitors" name="competitors" rows="2">${e((profile.competitors || []).join('\n'))}</textarea></label>
        <label class="form-label" for="bpVisual">Visual Identity <textarea id="bpVisual" name="visual_identity" rows="2">${e(profile.visual_identity || '')}</textarea></label>
      </div>
      <div class="intel-grid-2">
        <label class="form-label" for="bpLogo">Logo URL or Uploaded Path <input id="bpLogo" name="logo_url" value="${e(profile.logo_url || '')}" placeholder="https://... or /uploads/..." /></label>
        <label class="form-label" for="bpRestrict">Content Restrictions (comma-separated forbidden claims/words) <input id="bpRestrict" name="content_restrictions" value="${e(profile.content_restrictions || '')}" placeholder="e.g. guaranteed results, miracle cure" /></label>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-subtle" data-action="close-modal">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Brand Profile ${icon('check')}</button>
      </div>
    </form>
  `);
}

function newCampaignModal() {
  openModal('Create New Marketing Campaign', `
    <form id="campaignForm" class="form-stack">
      <label class="form-label">
        Campaign Name
        <input name="name" required maxlength="180" minlength="3" placeholder="e.g. Life Education — Awareness Drive 2026" />
      </label>

      <label class="form-label">
        Primary Marketing Objective
        <select name="objective" required>
          ${[
            ['awareness', 'Brand Awareness'],
            ['trust', 'Build Trust & Credibility'],
            ['traffic', 'Drive Website Visits'],
            ['lead', 'Lead Generation'],
            ['sales', 'Product Sales & Conversions'],
            ['enrollment', 'Program Enrollment'],
            ['retention', 'Community Retention']
          ].map(a => `<option value="${a[0]}">${a[1]}</option>`).join('')}
        </select>
      </label>

      <div class="form-label">
        <span>Participating Brands</span>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px; padding:14px; background:var(--bg-surface-elevated); border:1px solid var(--border-subtle); border-radius:var(--radius-md);">
          ${optionsForBrands(['yuj-foundation'])}
        </div>
      </div>

      <div class="form-help">
        Every selected brand must have at least one configured social channel account. Newly created campaigns initialize as drafts.
      </div>

      <div class="form-actions">
        <button type="button" class="btn btn-subtle" data-action="close-modal">Cancel</button>
        <button class="btn btn-primary" type="submit">Create Draft Campaign ${icon('arrow')}</button>
      </div>
    </form>
  `);
}

function renderRequestModal(slotId) {
  const slot = state.plans.flatMap(p => p.slots || []).find(s => s.id === slotId);
  if (!slot) {
    toast('Editorial slot not found. Refreshing plans...', 'error');
    return;
  }
  if (!isDemo() && Array.isArray(state.renderer?.brands) && !state.renderer.brands.includes(slot.brand)) {
    toast('Renderer has no approved asset profile for ' + brandName(slot.brand) + '. Configure logos first.', 'error');
    return;
  }
  const candidates = state.accounts.filter(a => a.brand === slot.brand && a.platform === slot.platform && a.ready);

  openModal('Generate Branded Creative', `
    <div class="notice info" style="margin-bottom:18px;">
      ${icon('shield')} Submits to Engine15 Renderer Adapter. Generated assets return as unapproved drafts in the Review Queue.
    </div>

    <form id="productionForm" class="form-stack" data-slot-id="${e(slot.id)}">
      <div class="form-label">
        <span>Editorial Topic</span>
        <div class="code-field">${e(slot.topic)}</div>
      </div>

      <div class="form-row">
        <label class="form-label">
          Target Audience
          <input name="audience" minlength="2" maxlength="100" value="YUJ Community" required />
        </label>
        <label class="form-label">
          Editorial Tone
          <select name="tone">
            <option value="educational">Educational</option>
            <option value="warm">Warm & Conversational</option>
            <option value="direct">Direct & Clear</option>
            <option value="playful">Playful & Inspiring</option>
          </select>
        </label>
      </div>

      <label class="form-label">
        Human-Verified Facts · 1 to 6 statements (one per line)
        <textarea name="facts" required rows="4" placeholder="Enter statements verified by your team. No invented claims or promises.">${state.creativeFacts.join('\n')}</textarea>
        <small>Maximum 280 characters per fact statement. Engine15 uses verified facts as source truth.</small>
      </label>

      <div class="form-row">
        <label class="form-label">
          Call to Action (CTA)
          <input name="cta" maxlength="140" value="Learn more" />
        </label>
        <label class="form-label">
          Language
          <select name="language">
            <option value="en">English</option>
            <option value="hi">Hindi</option>
            <option value="hinglish">Hinglish</option>
          </select>
        </label>
      </div>

      <div class="form-row">
        <label class="form-label">
          Aspect Ratio Dimensions
          <select name="size">
            <option value="1080x1350">Portrait · 1080 × 1350 (4:5)</option>
            <option value="1080x1080">Square · 1080 × 1080 (1:1)</option>
            <option value="1200x1080">Landscape · 1200 × 1080 (1.11:1)</option>
          </select>
        </label>
        <label class="form-label">
          Template Archetype ID (Optional)
          <input name="template_id" maxlength="120" placeholder="Default archetype" />
        </label>
      </div>

      <label class="form-label">
        Optional Auto-Schedule Account (Post-Approval)
        <select name="account">
          <option value="">No automatic schedule (Reviewer decides)</option>
          ${candidates.map(a => `<option value="${e(a.id)}">${e(a.label)}</option>`).join('')}
        </select>
      </label>

      <label class="checkbox-line">
        <input type="checkbox" name="auto_schedule" />
        <span>After a human reviewer explicitly approves this creative, automatically schedule it to the chosen account.</span>
      </label>

      <div class="form-actions">
        <button class="btn btn-subtle" data-action="close-modal" type="button">Cancel</button>
        <button class="btn btn-primary" type="submit">${icon('sparkles')} Submit Render Request</button>
      </div>
    </form>
  `);
}

function reviewModal(id) {
  const c = state.content.find(c => c.id === id);
  if (!c) return toast('Creative record not found', 'error');
  const url = previewUrl(c);
  const score = state.contentScores?.[c.id] || buildDemoQualityScore({ content: c, brand_id: c.brand });
  const verInfo = state.contentVersions?.[c.id];
  const brief = c.creative_brief || null;
  const editable = c.status === 'draft' || c.status === 'changes_requested';

  openModal(editable ? 'Review, Audit Quality & Edit Creative' : 'Creative Details', `
    <div class="form-stack">
      <div style="display:flex; gap:18px; align-items:flex-start;">
        <div style="height:150px; width:120px; flex-shrink:0; border-radius:var(--radius-md); background:var(--bg-surface-elevated); border:1px solid var(--border-subtle); overflow:hidden;">
          ${url ? `
            <img src="${e(url)}" alt="Creative preview" style="height:100%; width:100%; object-fit:cover;" />
          ` : `
            <div class="faux-preview green" style="padding:10px;">
              <span class="faux-brand" style="font-size:7px;">YUJ</span>
              <span class="faux-title" style="font-size:12px;">Visual Preview</span>
              <span class="faux-bottom" style="font-size:7px;">DRAFT IMAGE</span>
            </div>
          `}
        </div>
        <div>
          <div class="eyebrow">${e(brandName(c.brand))} · VERSION ${e(c.current_version || 1)}</div>
          <h3 style="font-size:18px; font-weight:750; margin:4px 0 8px; color:var(--text-primary);">${e(campaignName(c.campaign_id))}</h3>
          <div style="margin-bottom:8px; display:flex; gap:6px; flex-wrap:wrap;">
            ${tag(c.status)}
            <span class="tag">${e(c.content_type || 'image')}</span>
            <span class="tag">${e((c.language || 'en').toUpperCase())}</span>
          </div>
          <p class="muted" style="font-size:13.5px;">
            AI-assisted outputs remain editable drafts locked to version history. Any edit invalidates prior approval.
          </p>
        </div>
      </div>

      ${renderQualityScorecardHtml(score)}

      <div style="display:flex; justify-content:flex-end;">
        <button type="button" class="btn btn-sm btn-subtle" data-action="score-content" data-id="${e(c.id)}">
          ${icon('shield')} Re-run 8-Point Quality Audit
        </button>
      </div>

      <form id="reviewForm" data-id="${e(c.id)}" class="form-stack">
        <div class="intel-grid-2">
          <label class="form-label" for="revType">
            Content Type
            <select id="revType" name="content_type" ${editable ? '' : 'disabled'}>
              ${['image', 'carousel', 'reel', 'story', 'short_form_video', 'text'].map(t => `<option value="${t}" ${(c.content_type || 'image') === t ? 'selected' : ''}>${t}</option>`).join('')}
            </select>
          </label>
          <label class="form-label" for="revCat">
            Category
            <select id="revCat" name="category" ${editable ? '' : 'disabled'}>
              ${['educational', 'promotional', 'product_announcement', 'campaign_creative'].map(ct => `<option value="${ct}" ${(c.category || 'campaign_creative') === ct ? 'selected' : ''}>${ct.replaceAll('_', ' ')}</option>`).join('')}
            </select>
          </label>
        </div>
        <label class="form-label" for="revCaption">
          Post Caption
          <textarea id="revCaption" name="caption" rows="4" required maxlength="5000" ${editable ? '' : 'readonly'}>${e(c.caption)}</textarea>
        </label>
        <label class="form-label" for="revHashtags">
          Hashtags (space or comma separated)
          <input id="revHashtags" type="text" name="hashtags" value="${e((c.hashtags || []).join(' '))}" ${editable ? '' : 'readonly'} />
        </label>
        <label class="form-label" for="revAltText">
          Accessibility Alt Text
          <textarea id="revAltText" name="alt_text" rows="2" maxlength="1000" ${editable ? '' : 'readonly'}>${e(c.alt_text || '')}</textarea>
        </label>

        ${brief ? `
          <details class="panel panel-pad" style="background:var(--bg-surface-elevated);" open>
            <summary style="cursor:pointer; font-weight:700; font-size:13.5px;">Editable Creative Brief (${e(brief.format_type || c.content_type)})</summary>
            <div class="form-stack" style="margin-top:10px;">
              <label class="form-label" for="revConcept">Concept <textarea id="revConcept" name="brief_concept" rows="2" ${editable ? '' : 'readonly'}>${e(brief.concept || '')}</textarea></label>
              <label class="form-label" for="revHook">Hook <input id="revHook" type="text" name="brief_hook" value="${e(brief.hook || '')}" ${editable ? '' : 'readonly'} /></label>
              <label class="form-label" for="revVisual">Visual Direction <textarea id="revVisual" name="brief_visual_direction" rows="2" ${editable ? '' : 'readonly'}>${e(brief.visual_direction || '')}</textarea></label>
              <label class="form-label" for="revCta">CTA <input id="revCta" type="text" name="brief_cta" value="${e(brief.cta || '')}" ${editable ? '' : 'readonly'} /></label>
            </div>
          </details>
        ` : ''}

        ${verInfo?.versions?.length ? `
          <div style="font-size:12px; color:var(--text-muted); padding:8px 10px; border-radius:var(--radius-md); background:var(--bg-surface-elevated);">
            <b>Version History:</b> ${verInfo.versions.map(v => `v${e(v.version_number)} (${dateLabel(v.created_at)})`).join(' · ')}
          </div>
        ` : ''}

        <div class="form-help">
          Human reviewer certification is required before scheduling. Quality audits never auto-approve.
        </div>

        <div class="form-actions">
          <button class="btn btn-subtle" type="button" data-action="close-modal">Close</button>
          <button class="btn btn-subtle" type="button" data-action="duplicate-content" data-id="${e(c.id)}">Duplicate</button>
          ${editable ? `
            <button class="btn btn-subtle" type="submit">Save New Version</button>
            <button class="btn btn-subtle" type="button" data-action="request-changes" data-id="${e(c.id)}">Request Changes</button>
            <button class="btn btn-danger" type="button" data-action="reject" data-id="${e(c.id)}">Reject</button>
            <button class="btn btn-primary" type="button" data-action="approve" data-id="${e(c.id)}">
              ${icon('check')} Approve Creative
            </button>
          ` : c.status === 'approved' ? `
            <button class="btn btn-primary" type="button" data-action="schedule" data-id="${e(c.id)}">
              ${icon('calendar')} Schedule Approved Post
            </button>
          ` : ''}
        </div>
      </form>
    </div>
  `);
}

function scheduleModal(contentId) {
  const c = state.content.find(x => x.id === contentId);
  if (!c) return toast('Content not found', 'error');
  if (c.status !== 'approved') return toast('Only approved content can be scheduled', 'error');
  const brandMatches = state.accounts.filter(a => a.brand === c.brand && a.ready);
  const matching = brandMatches.length ? brandMatches : state.accounts.filter(a => a.ready);
  const unready = state.accounts.filter(a => (!c.brand || a.brand === c.brand) && !a.ready);
  const cType = String(c.content_type || 'image').toLowerCase();
  const capLen = String(c.caption || '').length;
  const compatWarnings = [];
  if ((cType === 'image' || cType === 'text') && matching.some(a => String(a.platform || '').toLowerCase() === 'youtube')) {
    compatWarnings.push('YouTube only supports video posts — uncheck YouTube accounts for image/text drafts.');
  }
  if (capLen > 2200 && matching.some(a => String(a.platform || '').toLowerCase() === 'instagram')) {
    compatWarnings.push(`Caption is ${capLen} chars (Instagram limit is 2,200).`);
  }
  const when = new Date(Date.now() + 86400000);
  when.setHours(18, 0, 0, 0);
  const localDateTime = `${localISO(when)}T18:00`;

  openModal('Schedule Approved Creative', `
    <div class="notice info" style="margin-bottom:14px;">
      ${icon('check')} Creative is certified by human reviewer. A scheduled publishing job will be generated.
    </div>
    ${compatWarnings.length ? `<div class="notice warn" style="margin-bottom:14px;">${compatWarnings.map(w => e(w)).join('<br/>')}</div>` : ''}

    <form id="scheduleForm" data-id="${e(contentId)}" class="form-stack">
      <label class="form-label">
        Scheduled Date & Time (Asia/Kolkata)
        <input type="datetime-local" id="scheduleAtInput" name="scheduled_at" value="${localDateTime}" required />
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;">
          <span class="muted" style="font-size:12px;align-self:center;">Best slots:</span>
          <button type="button" class="btn btn-sm btn-subtle" data-action="apply-best-time" data-time="${localISO(when)}T10:00">Morning 10:00</button>
          <button type="button" class="btn btn-sm btn-subtle" data-action="apply-best-time" data-time="${localISO(when)}T13:00">Midday 13:00</button>
          <button type="button" class="btn btn-sm btn-subtle" data-action="apply-best-time" data-time="${localISO(when)}T19:30">Prime 19:30</button>
        </div>
      </label>

      <div class="form-label">
        <span>Target Social Channel Accounts</span>
        <div style="display:grid; gap:10px; padding:14px; background:var(--bg-surface-elevated); border:1px solid var(--border-subtle); border-radius:var(--radius-md);">
          ${matching.length ? matching.map(a => {
            const plat = String(a.platform || '').toLowerCase();
            const ytBlocked = plat === 'youtube' && (cType === 'image' || cType === 'text');
            return `
            <label class="checkbox-line" ${ytBlocked ? 'title="YouTube requires video content"' : ''}>
              <input name="account_ids" type="checkbox" value="${e(a.id)}" ${ytBlocked ? '' : 'checked'} />
              <span>${e(a.label)} (${e(a.platform)})</span>
              ${ytBlocked ? '<span class="tag warn" style="margin-left:auto;font-size:11px;">Video required</span>' : '<span class="tag good" style="margin-left:auto;font-size:11px;">Connected</span>'}
            </label>`;
          }).join('') : '<span class="muted">No eligible accounts found for this brand.</span>'}
          ${unready.map(a => `
            <label class="checkbox-line" style="opacity:0.6;cursor:not-allowed;" title="Reconnect in Connections & Settings">
              <input type="checkbox" disabled />
              <span>${e(a.label)} (${e(a.platform)})</span>
              <span class="tag warn" style="margin-left:auto;font-size:11px;">Reconnect needed</span>
            </label>
          `).join('')}
        </div>
      </div>

      <div class="form-actions">
        <button type="button" class="btn btn-subtle" data-action="close-modal">Cancel</button>
        <button type="submit" class="btn btn-primary" ${matching.length ? '' : 'disabled'}>
          Schedule Post ${icon('calendar')}
        </button>
      </div>
    </form>
  `);
}

function uploadModal() {
  openModal('Upload Reviewable Draft Asset', `
    <form id="uploadForm" class="form-stack">
      <label class="form-label">
        Brand Association
        <select name="brand">
          ${getKnownBrands().map(b => `
            <option value="${e(b)}">${e(brandName(b))}</option>
          `).join('')}
        </select>
      </label>

      <label class="form-label">
        Image File (PNG, JPEG, WEBP · Max 8MB)
        <input type="file" name="file" accept="image/png,image/jpeg,image/webp" required />
        <small>Uploaded assets are stored securely by Social Studio and initialized as drafts.</small>
      </label>
      <div id="uploadFormCompatMsg" class="notice error" hidden style="margin-bottom:8px;"></div>

      <label class="form-label">
        Initial Post Caption
        <textarea name="caption" required maxlength="2200" placeholder="Write a factual, engaging caption..."></textarea>
      </label>

      <label class="form-label">
        Optional Campaign Link
        <select name="campaign_id">
          <option value="">No campaign</option>
          ${state.campaigns.map(c => `<option value="${e(c.id)}">${e(c.name)}</option>`).join('')}
        </select>
      </label>

      <div class="notice info">
        ${icon('shield')} Uploading creates an unapproved draft. It does NOT publish directly to any social account.
      </div>

      <div class="form-actions">
        <button class="btn btn-subtle" data-action="close-modal" type="button">Cancel</button>
        <button class="btn btn-primary" type="submit">${icon('upload')} Upload to Review Queue</button>
      </div>
    </form>
  `);
  const fileEl = document.querySelector('#uploadForm input[type="file"]');
  const msgEl = $('uploadFormCompatMsg');
  const submitEl = document.querySelector('#uploadForm button[type="submit"]');
  fileEl?.addEventListener('change', () => {
    const f = fileEl.files?.[0];
    if (!f || !msgEl) return;
    msgEl.hidden = true;
    if (submitEl) submitEl.disabled = false;
    if (!/^image\/(png|jpeg|webp)$/.test(f.type)) {
      msgEl.textContent = 'Unsupported file type. Only PNG, JPEG, and WEBP are accepted.';
      msgEl.hidden = false;
      if (submitEl) submitEl.disabled = true;
      return;
    }
    if (f.size > 8 * 1024 * 1024) {
      msgEl.textContent = 'Image exceeds 8MB size limit.';
      msgEl.hidden = false;
      if (submitEl) submitEl.disabled = true;
      return;
    }
    if (typeof Image !== 'undefined' && typeof URL !== 'undefined') {
      const url = URL.createObjectURL(f);
      const img = new Image();
      img.onload = () => {
        const w = img.naturalWidth, h = img.naturalHeight;
        URL.revokeObjectURL(url);
        const ratio = h ? w / h : 0;
        if (w < 320 || h < 320) {
          msgEl.textContent = `Image (${w}x${h}) is smaller than the 320x320px minimum.`;
          msgEl.hidden = false;
          if (submitEl) submitEl.disabled = true;
        } else if (ratio < 0.5 || ratio > 2.0) {
          msgEl.textContent = `Image aspect ratio (${ratio.toFixed(2)}) must be between 0.5 and 2.0 for sharing.`;
          msgEl.hidden = false;
          if (submitEl) submitEl.disabled = true;
        }
      };
      img.onerror = () => {
        URL.revokeObjectURL(url);
        msgEl.textContent = 'File could not be decoded as a valid image.';
        msgEl.hidden = false;
        if (submitEl) submitEl.disabled = true;
      };
      img.src = url;
    }
  });
}

function bulkScheduleModal() {
  const approvedList = state.content.filter(c => c.status === 'approved');
  const readyAccs = state.accounts.filter(a => a.ready);
  const when = new Date(Date.now() + 86400000);
  when.setHours(18, 0, 0, 0);
  const defaultLocal = `${localISO(when)}T18:00`;
  openModal('Bulk Schedule Approved Posts', `
    <form id="bulkScheduleForm" class="form-stack">
      <div class="form-label">
        <span>Approved Content Items</span>
        <div style="display:grid; gap:8px; max-height:180px; overflow:auto; padding:12px; background:var(--bg-surface-elevated); border:1px solid var(--border-subtle); border-radius:var(--radius-md);">
          ${approvedList.length ? approvedList.map(c => `
            <label class="checkbox-line">
              <input name="content_ids" type="checkbox" value="${e(c.id)}" checked />
              <span>${e(trunc(c.caption, 56))} (${e(brandName(c.brand))} · ${e(c.content_type || 'image')})</span>
            </label>
          `).join('') : '<span class="muted">No approved content waiting to be scheduled.</span>'}
        </div>
      </div>
      <div class="form-label">
        <span>Target Accounts</span>
        <div style="display:grid; gap:8px; max-height:140px; overflow:auto; padding:12px; background:var(--bg-surface-elevated); border:1px solid var(--border-subtle); border-radius:var(--radius-md);">
          ${readyAccs.length ? readyAccs.map(a => `
            <label class="checkbox-line">
              <input name="account_ids" type="checkbox" value="${e(a.id)}" checked />
              <span>${e(a.label)}</span>
            </label>
          `).join('') : '<span class="muted">No eligible connected accounts.</span>'}
        </div>
      </div>
      <div class="intel-grid-2">
        <label class="form-label">First Slot Date &amp; Time <input type="datetime-local" id="bulkStartAtInput" name="start_at" value="${defaultLocal}" required /></label>
        <label class="form-label">Hours Between Posts <input type="number" name="interval_hours" min="1" max="168" value="24" required /></label>
      </div>
      <div style="display:flex; gap:6px; flex-wrap:wrap;">
        <span class="muted" style="font-size:12px; align-self:center;">Best daily slots:</span>
        ${[['Morning 10:00', '10:00'], ['Midday 13:00', '13:00'], ['Prime 19:30', '19:30']].map(([lbl, tm]) => {
          const dPart = String(defaultLocal).split('T')[0];
          return `<button type="button" class="btn btn-sm btn-subtle" data-action="apply-bulk-best-time" data-time="${dPart}T${tm}">${lbl}</button>`;
        }).join('')}
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-subtle" data-action="close-modal">Cancel</button>
        <button type="submit" class="btn btn-primary" ${(approvedList.length && readyAccs.length) ? '' : 'disabled'}>Schedule Selected</button>
      </div>
    </form>
  `);
}

function jobModal(id) {
  const j = [...(state.calendarEntries || []), ...state.jobs].find(x => x.id === id);
  if (!j) return toast('Publishing job not found', 'error');
  const c = state.content.find(x => x.id === j.content_id);
  const future = ['scheduled', 'retry', 'held'].includes(j.status);
  const newDate = new Date(Date.now() + 86400000);
  newDate.setHours(18, 0, 0, 0);

  const pLabel = j.platform === 'instagram' ? 'Instagram' : j.platform === 'facebook' ? 'Facebook' : 'LinkedIn';
  const pIcon = j.platform === 'instagram' ? 'instagram' : j.platform === 'facebook' ? 'facebook' : 'linkedin';
  const preview = previewUrl(c);

  openModal('Publishing Dispatch Details', `
    <div class="form-stack">
      <div style="display:flex; gap:16px; align-items:flex-start; margin-bottom:12px;">
        <div style="width:72px; height:72px; border-radius:var(--radius-md); background:var(--bg-surface-elevated); border:1px solid var(--border-medium); display:flex; align-items:center; justify-content:center; overflow:hidden; flex-shrink:0;">
          ${preview ? `<img src="${e(preview)}" alt="Creative preview" style="width:100%; height:100%; object-fit:cover;" />` : `
            <div style="color:var(--primary-accent);">${icon('image')}</div>
          `}
        </div>
        <div style="flex:1;">
          <div style="display:flex; justify-content:space-between; align-items:flex-start;">
            <div style="font-size:12px; font-weight:750; color:var(--text-muted); text-transform:uppercase;">${e(brandName(c?.brand || j.brand))}</div>
            ${tag(j.status)}
          </div>
          <h3 style="font-size:16px; font-weight:750; margin:4px 0 6px; color:var(--text-primary); line-height:1.35;">
            ${e(c?.caption || j.caption_preview || 'Publishing job')}
          </h3>
          <div class="muted" style="font-size:13px; display:flex; align-items:center; gap:6px;">
            ${icon(pIcon)} <span>${e(pLabel)}</span> · <span>${e(accountName(j.account_id))}</span>
          </div>
        </div>
      </div>

      <div class="setting-row">
        <div>
          <strong>Scheduled Dispatch Timestamp</strong>
          <small>${e(timeLabel(j.run_at))} (Asia/Kolkata)</small>
        </div>
        <span class="tag">${e(j.platform.toUpperCase())}</span>
      </div>

      <div class="setting-row">
        <div>
          <strong>Remote Publication Receipt</strong>
          <small>${e(j.remote_post_id ? `Verified Post ID: ${j.remote_post_id}` : (j.error ? `Error: ${j.error}` : 'Awaiting automatic queue dispatch'))}</small>
        </div>
        ${j.remote_post_id ? `<span class="tag good">${icon('check')} Verified Receipt</span>` : (j.error ? `<span class="tag bad">Failed</span>` : '')}
      </div>
      ${j.permalink ? `<div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap; font-size:12.5px;"><a href="${e(j.permalink)}" target="_blank" rel="noopener noreferrer">View Live Post ↗</a>${String(j.platform || '').toLowerCase() === 'youtube' && j.remote_post_id && j.account_id ? `<button class="btn btn-sm btn-subtle" type="button" data-action="yt-comments" data-account="${e(j.account_id)}" data-video="${e(j.remote_post_id)}">YouTube Comments &amp; Stats</button>` : ''}</div>` : ''}

      ${j.error ? `
        <div class="notice error" style="margin-top:12px; background:rgba(239, 68, 68, 0.14); border:1px solid rgba(239, 68, 68, 0.4); color:#fca5a5; padding:12px 14px; border-radius:var(--radius-md); font-size:13px; line-height:1.5;">
          <strong style="display:block; margin-bottom:4px; color:#f87171;">Dispatch Alert (${e(j.platform || 'social')}):</strong>
          <span>${e(j.error)}</span>
        </div>
      ` : ''}

      ${future && (j.status === 'scheduled' || j.status === 'held') ? `
        <form id="rescheduleForm" data-id="${e(j.id)}" class="form-stack" style="margin-top:14px; padding-top:14px; border-top:1px solid var(--border-subtle);">
          <label class="form-label">
            Reschedule to New Time
            <input type="datetime-local" name="scheduled_at" value="${localISO(newDate)}T18:00" required />
          </label>
          <div class="form-actions" style="margin-top:8px;">
            <button class="btn btn-subtle" data-action="close-modal" type="button">Cancel</button>
            <button class="btn btn-primary" type="submit">Confirm Reschedule</button>
          </div>
        </form>
      ` : `
        <div class="notice info" style="margin-top:10px;">
          ${icon('info')} Job status: ${e(j.status)}.
        </div>
        <div class="form-actions" style="margin-top:12px;">
          <button class="btn btn-subtle" data-action="close-modal" type="button">Close</button>
          ${j.status === 'uncertain' ? `<button class="btn btn-primary" type="button" data-action="reconcile-job" data-id="${e(j.id)}">Reconcile with Platform</button>` : ''}
          ${['failed', 'dead_letter', 'cancelled'].includes(j.status) ? `<button class="btn btn-primary" type="button" data-action="retry-job" data-id="${e(j.id)}">Retry Publish Job</button>` : ''}
        </div>
      `}
    </div>
  `);
}

const SAAS_NOTIFICATION_EVENTS = [
  ['content_awaiting_approval', 'Content awaiting approval'],
  ['content_approved', 'Content approved'],
  ['content_rejected', 'Content rejected'],
  ['upcoming_publishing', 'Upcoming scheduled post'],
  ['post_published', 'Post successfully published'],
  ['publishing_failed', 'Publishing failed'],
  ['instagram_token_expiring', 'Instagram token expiring'],
  ['account_disconnected', 'Account disconnected'],
  ['scheduled_job_failed', 'Scheduled job failed'],
  ['worker_failed', 'Worker or queue failure']
];

function showUpgradePromptModal(detail) {
  openModal('Workspace Plan Upgrade Required', `
    <div class="form-stack">
      <div class="notice">${icon('alert')} ${e(detail?.message || 'Workspace limit reached.')}</div>
      <div class="setting-row"><span>Current Plan Tier</span><strong>${e(detail?.plan_tier || 'STARTER')}</strong></div>
      <div class="setting-row"><span>Recommended Tier</span><strong class="tag good">${e(detail?.recommended_tier || 'PRO')}</strong></div>
      <div class="form-actions">
        <button type="button" class="btn btn-subtle" data-action="close-modal">Dismiss</button>
        <button type="button" class="btn btn-primary" data-action="checkout-tier" data-tier="${e(detail?.recommended_tier || 'PRO')}">View Billing &amp; Upgrade</button>
      </div>
    </div>
  `);
}

function workspaceSwitcherModal() {
  const wks = state.workspaces || [];
  openModal('Switch SaaS Workspace', `
    <div class="form-stack">
      ${wks.map(w => `
        <div class="setting-row">
          <div>
            <strong>${e(w.name)}</strong>
            <small>${e(String(w.kind || 'standard').toUpperCase())} · ${e(w.plan_tier)} · Role: ${e(w.your_role || 'OWNER')}</small>
          </div>
          ${w.id === state.workspaceId
            ? '<span class="tag good">Current</span>'
            : `<button type="button" class="btn btn-sm btn-primary" data-action="switch-workspace" data-id="${e(w.id)}">Switch</button>`}
        </div>
      `).join('')}
      <div class="form-actions" style="margin-top:8px;">
        <button type="button" class="btn btn-subtle" data-action="navigate" data-target="saas">Manage Workspaces &amp; Team ↗</button>
      </div>
    </div>
  `);
}

function memberPermissionsModal(targetUserId) {
  const member = (state.membersData?.members || []).find(m => m.user_id === targetUserId);
  if (!member) return toast('Team member not found', 'error');
  const existingMap = new Map((member.brand_permissions || []).map(bp => [bp.brand_id, bp]));
  openModal(`Team Permissions · ${member.full_name || member.email}`, `
    <form id="memberPermsForm" data-user-id="${e(member.user_id)}" class="form-stack">
      <label class="form-label" for="mpRole">Workspace Role
        <select id="mpRole" name="role" class="select">
          ${['OWNER', 'ADMIN', 'EDITOR', 'APPROVER', 'VIEWER'].map(r => `<option value="${r}" ${member.role === r ? 'selected' : ''}>${r}</option>`).join('')}
        </select>
      </label>
      <label class="form-label" for="mpMode">Brand Access Boundary
        <select id="mpMode" name="brand_access_mode" class="select">
          <option value="all" ${member.brand_access_mode !== 'restricted' ? 'selected' : ''}>All Brands in Workspace</option>
          <option value="restricted" ${member.brand_access_mode === 'restricted' ? 'selected' : ''}>Restricted to Selected Brands</option>
        </select>
      </label>
      <div class="form-group">
        <div class="form-label" style="margin-bottom:6px;">Per-Brand ACLs (used when Restricted)</div>
        ${(state.brands || []).map(b => {
          const bp = existingMap.get(b.id) || {};
          return `
            <div class="setting-row" style="gap:8px; flex-wrap:wrap;">
              <strong>${e(b.name)}</strong>
              <div style="display:flex; gap:10px; flex-wrap:wrap; font-size:12px;">
                <label class="checkbox-line"><input type="checkbox" name="bp_${e(b.id)}_view" ${bp.can_view ? 'checked' : ''} />View</label>
                <label class="checkbox-line"><input type="checkbox" name="bp_${e(b.id)}_edit" ${bp.can_edit ? 'checked' : ''} />Edit</label>
                <label class="checkbox-line"><input type="checkbox" name="bp_${e(b.id)}_approve" ${bp.can_approve ? 'checked' : ''} />Approve</label>
                <label class="checkbox-line"><input type="checkbox" name="bp_${e(b.id)}_publish" ${bp.can_publish ? 'checked' : ''} />Publish</label>
              </div>
            </div>
          `;
        }).join('')}
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-subtle" data-action="close-modal">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Role &amp; Brand ACLs</button>
      </div>
    </form>
  `);
}

function notificationsModal() {
  const alerts = state.ops.alerts || [];
  const drafts = state.content.filter(c => c.status === 'draft');
  const feed = state.notifications || [];
  const prefs = state.notificationPrefs || { in_app_enabled: true, email_enabled: false, email_address: '', events: {} };

  openModal('Notifications Center & Email Preferences', `
    <div class="form-stack">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
        <strong>Activity Notifications (${feed.filter(n => !n.read).length} unread)</strong>
        <button type="button" class="btn btn-sm btn-subtle" data-action="mark-all-notifications-read">Mark All Read</button>
      </div>

      ${alerts.map(a => `
        <div class="notice">${icon('alert')} ${e(a.kind.replaceAll('_', ' '))} · ${e(String(a.count || 1))} affected</div>
      `).join('')}

      ${drafts.length ? `
        <div class="notice info">${icon('check')} ${drafts.length} creative draft${drafts.length > 1 ? 's' : ''} awaiting human approval.</div>
      ` : ''}

      <div class="card-list" style="max-height:240px; overflow:auto;">
        ${feed.slice(0, 12).map(n => `
          <div class="saas-notif-row ${n.read ? '' : 'unread'}">
            <div>
              <strong>${e(n.title)}</strong>
              <small style="display:block;" class="muted">${e(n.message)}</small>
              <small class="muted">${e(n.event_type)} · Email: ${e(n.email_status || 'skipped')}</small>
            </div>
            ${!n.read ? `<button type="button" class="btn btn-sm btn-subtle" data-action="mark-notification-read" data-id="${e(n.id)}">Read</button>` : '<span class="tag good">Read</span>'}
          </div>
        `).join('') || '<div class="muted">No event notifications recorded yet.</div>'}
      </div>

      <hr style="border:0; border-top:1px solid var(--border-subtle); margin:6px 0;" />
      <form id="notifPrefsForm" class="form-stack">
        <strong>Notification Channels &amp; Event Preferences</strong>
        <div class="intel-grid-2">
          <label class="checkbox-line"><input type="checkbox" name="in_app_enabled" ${prefs.in_app_enabled !== false ? 'checked' : ''} /><span>In-App Alerts Enabled</span></label>
          <label class="checkbox-line"><input type="checkbox" name="email_enabled" ${prefs.email_enabled ? 'checked' : ''} /><span>Email Notifications (when SMTP/Resend configured)</span></label>
        </div>
        <label class="form-label" for="npEmailAddr">Email Recipient <input id="npEmailAddr" name="email_address" type="email" value="${e(prefs.email_address || '')}" placeholder="alerts@company.com" /></label>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; font-size:12.5px;">
          ${SAAS_NOTIFICATION_EVENTS.map(([evKey, evLabel]) => {
            const evCfg = prefs.events?.[evKey];
            const isChecked = typeof evCfg === 'object' ? (evCfg.in_app !== false || evCfg.email !== false) : (evCfg !== false);
            return `<label class="checkbox-line"><input type="checkbox" name="ev_${e(evKey)}" ${isChecked ? 'checked' : ''} /><span>${e(evLabel)}</span></label>`;
          }).join('')}
        </div>
        <div class="form-actions">
          <button type="button" class="btn btn-subtle" data-action="navigate" data-target="reviews">Review Queue</button>
          <button type="submit" class="btn btn-primary">Save Preferences</button>
        </div>
      </form>
    </div>
  `);
}

// --------------------------------------------------------------------------
// 20. FORM & ACTION DISPATCHERS
// --------------------------------------------------------------------------
function assertAuthenticatedForWrite() {
  if (!isDemo() && state.authExpired) {
    handleUnauthorizedSession();
    throw new ApiError('UNAUTHORIZED', 'Your session has expired. Please sign in again.', { status: 401 });
  }
}

function assertValidResponse(res, message = 'Server returned an empty or invalid response.') {
  if (res === null || res === undefined) {
    throw new ApiError('INVALID_RESPONSE', message);
  }
  return res;
}

function notifyScheduleResult(result, label = 'Scheduling') {
  if (!result || (typeof result !== 'object' && !Array.isArray(result))) {
    throw new ApiError('INVALID_RESPONSE', `Invalid ${label.toLowerCase()} response from server.`);
  }
  const jobs = Array.isArray(result)
    ? result
    : Array.isArray(result.jobs)
      ? result.jobs
      : null;
  if (!jobs && typeof result.scheduled_count !== 'number') {
    throw new ApiError('INVALID_RESPONSE', `Invalid ${label.toLowerCase()} response from server.`);
  }

  if (jobs && jobs.length > 0) {
    const norm = j => String(j?.status || '').toUpperCase();
    const uncertainCount = jobs.filter(j => norm(j) === 'UNCERTAIN').length;
    const scheduledCount = jobs.filter(j => ['SCHEDULED', 'PROCESSING', 'QUEUED'].includes(norm(j))).length;
    const publishedCount = jobs.filter(j => norm(j) === 'PUBLISHED').length;
    const failedCount = jobs.filter(j => norm(j) === 'FAILED').length;

    if (uncertainCount > 0) {
      toast(UNCERTAIN_PUBLISH_MESSAGE, 'warning');
      return;
    }
    const okCount = scheduledCount + publishedCount;
    if (okCount > 0 && failedCount === 0) {
      toast(`Successfully scheduled ${okCount} publishing job(s).`);
      return;
    }
    if (okCount > 0 && failedCount > 0) {
      toast(`${okCount} scheduled; ${failedCount} failed. Check job details.`, 'warning');
      return;
    }
    toast(`${label} failed. No jobs were scheduled.`, 'error');
    return;
  }

  const count = typeof result.scheduled_count === 'number' ? result.scheduled_count : 0;
  const failedCount = typeof result.failed_count === 'number' ? result.failed_count : 0;
  if (count > 0 && failedCount === 0) {
    toast(`Successfully scheduled ${count} publishing job(s).`);
  } else if (count > 0 && failedCount > 0) {
    toast(`${count} scheduled; ${failedCount} failed. Check job details.`, 'warning');
  } else {
    toast(`${label} failed. No jobs were scheduled.`, 'error');
  }
}

function notifyActionError(err) {
  if (err?.isTimeout || err?.isUncertain) {
    toast(UNCERTAIN_PUBLISH_MESSAGE, 'warning');
    return;
  }
  toast(err?.message || 'Operation failed.', 'error');
}

async function sendJSON(path, body, method = 'POST') {
  assertAuthenticatedForWrite();
  return service(path, { method, body: JSON.stringify(body) });
}

function mutateDemo(fn, notice) {
  fn(state.data);
  saveDemo();
  applyDemoData();
  state.alertCount = (state.ops.alerts || []).length + state.content.filter(c => c.status === 'draft').length;
  closeModal();
  render();
  if (notice) toast(notice + ' (preview mode)');
}

const _READ_ONLY_ACTIONS = new Set([
  'close-modal', 'navigate', 'toggle-theme', 'pulse-filter', 'pulse-hover-point',
  'pulse-toggle-series', 'perf-date-picker', 'perf-channel-filter', 'set-perf-platform',
  'perf-campaign-filter', 'perf-hover-point', 'close-palette', 'toggle-campaign-view',
  'new-campaign', 'focus-campaign', 'review-tab', 'analytics-metric', 'analytics-period',
  'request-render', 'edit-brand-profile', 'new-brand', 'assistant-quick-prompt',
  'switch-caption-style', 'use-brief-variant', 'load-strategy-to-plan', 'schedule',
  'open-bulk-schedule', 'upload-draft', 'calendar-job', 'calendar-view-mode',
  'calendar-month-prev', 'calendar-month-next', 'calendar-month-today', 'calendar-select-date',
  'analytics-metric-tab', 'analytics-platform-tab', 'analytics-sort', 'calendar-prev',
  'calendar-next', 'calendar-today', 'saas-tab', 'open-workspace-switcher',
  'edit-member-perms', 'open-delete-account', 'logout'
]);

async function handleAction(btn) {
  if (!btn) return;
  const act = btn.dataset?.action, id = btn.dataset?.id, target = btn.dataset?.target;
  const isMutating = !_READ_ONLY_ACTIONS.has(act);
  if (state.busy && !['close-modal', 'navigate', 'toggle-theme'].includes(act)) return;

  const hadDisabledProp = typeof btn === 'object' && 'disabled' in btn;
  const prevDisabled = hadDisabledProp ? btn.disabled : false;
  if (isMutating) {
    state.busy = true;
    if (hadDisabledProp) btn.disabled = true;
  }

  try {
    if (isMutating && !isDemo()) {
      assertAuthenticatedForWrite();
    }
    if (act === 'close-modal') return closeModal();
    if (act === 'pulse-filter') {
      openModal('Filter Operations Pulse Date Range', `
        <div class="form-stack">
          <button type="button" class="btn btn-block ${(state.pulsePeriod || '30') === '7' ? 'btn-primary' : 'btn-subtle'}" data-action="set-pulse-period" data-period="7">Last 7 Days</button>
          <button type="button" class="btn btn-block ${(state.pulsePeriod || '30') === '30' ? 'btn-primary' : 'btn-subtle'}" data-action="set-pulse-period" data-period="30">Last 30 Days</button>
          <button type="button" class="btn btn-block ${(state.pulsePeriod || '30') === '90' ? 'btn-primary' : 'btn-subtle'}" data-action="set-pulse-period" data-period="90">Last 90 Days</button>
        </div>
      `);
      return;
    }
    if (act === 'set-pulse-period') {
      state.pulsePeriod = btn.dataset?.period || '30';
      state.analyticsPeriodDays = Number(state.pulsePeriod);
      closeModal();
      if (!isDemo()) {
        state.pulseLoading = true;
        render();
        service(`/v1/analytics/overview?days=${state.pulsePeriod}`)
          .then(data => {
            state.insights = data;
            state.pulseError = null;
          })
          .catch(err => {
            state.pulseError = err.message;
          })
          .finally(() => {
            state.pulseLoading = false;
            render();
          });
      } else {
        render();
      }
      return;
    }
    if (act === 'pulse-hover-point') {
      state.pulseHoverIndex = Number(btn.dataset?.index ?? 0);
      ccShowPulsePoint(btn);
      return;
    }
    if (act === 'pulse-toggle-series') {
      if (!state.pulseSeries) state.pulseSeries = { reach: true, views: true, eng: false };
      const k = btn.dataset?.series;
      if (k in state.pulseSeries) state.pulseSeries[k] = !state.pulseSeries[k];
      render();
      const again = typeof document !== 'undefined' && document.querySelector?.(`[data-action="pulse-toggle-series"][data-series="${k}"]`);
      if (again && again.focus) again.focus();
      return;
    }
    if (act === 'perf-date-picker') {
      openModal('Filter Performance Window', `
        <div class="form-stack">
          <button type="button" class="btn btn-block ${(state.perfPeriod || '30') === '7' ? 'btn-primary' : 'btn-subtle'}" data-action="set-perf-period" data-period="7">Last 7 Days</button>
          <button type="button" class="btn btn-block ${(state.perfPeriod || '30') === '30' ? 'btn-primary' : 'btn-subtle'}" data-action="set-perf-period" data-period="30">Last 30 Days</button>
          <button type="button" class="btn btn-block ${(state.perfPeriod || '30') === '90' ? 'btn-primary' : 'btn-subtle'}" data-action="set-perf-period" data-period="90">Last 90 Days</button>
        </div>
      `);
      return;
    }
    if (act === 'set-perf-period') {
      state.perfPeriod = btn.dataset?.period || '30';
      state.analyticsPeriodDays = Number(state.perfPeriod);
      closeModal();
      if (!isDemo()) {
        state.perfLoading = true;
        render();
        const params = new URLSearchParams();
        params.set('days', state.perfPeriod);
        if (state.perfCampaign) params.set('campaign_id', state.perfCampaign);
        service(`/v1/analytics/overview?${params.toString()}`)
          .then(data => {
            state.insights = data;
            state.perfError = null;
          })
          .catch(err => {
            state.perfError = err.message;
          })
          .finally(() => {
            state.perfLoading = false;
            render();
          });
      } else {
        render();
      }
      return;
    }
    if (act === 'perf-channel-filter') {
      const platforms = ['all', 'instagram', 'facebook', 'linkedin', 'tiktok', 'youtube'];
      openModal('Filter by Channel', `
        <div class="form-stack">
          ${platforms.map(p => `
            <button type="button" class="btn btn-block ${(state.perfPlatform || 'all') === p ? 'btn-primary' : 'btn-subtle'}" data-action="set-perf-platform" data-platform="${p}">
              ${p === 'all' ? 'All Channels (Multi-Platform)' : p.charAt(0).toUpperCase() + p.slice(1)}
            </button>
          `).join('')}
        </div>
      `);
      return;
    }
    if (act === 'set-perf-platform') {
      state.perfPlatform = btn.dataset?.platform || 'all';
      closeModal();
      render();
      return;
    }
    if (act === 'perf-campaign-filter') {
      openModal('Filter by Campaign', `
        <div class="form-stack">
          <button type="button" class="btn btn-block ${!state.perfCampaign ? 'btn-primary' : 'btn-subtle'}" data-action="set-perf-campaign" data-id="">
            All Campaigns (Aggregated View)
          </button>
          ${state.campaigns.map(c => `
            <button type="button" class="btn btn-block ${state.perfCampaign === c.id ? 'btn-primary' : 'btn-subtle'}" data-action="set-perf-campaign" data-id="${e(c.id)}">
              ${e(c.name)} (${e(c.status)})
            </button>
          `).join('')}
        </div>
      `);
      return;
    }
    if (act === 'set-perf-campaign') {
      state.perfCampaign = btn.dataset?.id || '';
      closeModal();
      if (!isDemo()) {
        state.perfLoading = true;
        render();
        const params = new URLSearchParams();
        params.set('days', state.perfPeriod || '30');
        if (state.perfCampaign) params.set('campaign_id', state.perfCampaign);
        service(`/v1/analytics/overview?${params.toString()}`)
          .then(data => {
            state.insights = data;
            state.perfError = null;
          })
          .catch(err => {
            state.perfError = err.message;
          })
          .finally(() => {
            state.perfLoading = false;
            render();
          });
      } else {
        render();
      }
      return;
    }
    if (act === 'perf-hover-point') {
      state.perfHoverIndex = Number(btn.dataset?.index ?? 0);
      render();
      return;
    }
    if (act === 'refresh-perf') {
      await refreshAll();
      toast('Performance metrics synchronized');
      return;
    }
    if (act === 'export-report') {
      const analytics = getAggregatedAnalytics();
      if (!isDemo()) {
        const params = new URLSearchParams({ days: String(state.perfPeriod || 30) });
        if (state.perfPlatform && state.perfPlatform !== 'all') params.set('platform', state.perfPlatform);
        if (state.perfCampaign) params.set('campaign_id', state.perfCampaign);
        if (state.perfBrand && state.perfBrand !== 'all') params.set('brand_id', state.perfBrand);
        const csvText = await gatewayFetch(`/api/v1/insights/export.csv?${params.toString()}`);
        if (typeof csvText !== 'string') throw new ApiError('INVALID_RESPONSE', 'Failed to export analytics CSV');
        if (typeof Blob !== 'undefined' && typeof URL !== 'undefined' && typeof document !== 'undefined' && URL.createObjectURL) {
          const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8' });
          const a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = `yuj_analytics_report_${new Date().toISOString().slice(0, 10)}.csv`;
          a.click();
          setTimeout(() => URL.revokeObjectURL(a.href), 2000);
        }
      } else {
        const rows = [
          ['platform', 'reach', 'views', 'likes', 'comments', 'shares', 'saved'].join(','),
          ...(analytics.platformBreakdown || []).map(g => [
            g.platform || 'instagram',
            g.reach ?? '',
            g.views ?? '',
            g.likes ?? '',
            g.comments ?? '',
            g.shares ?? '',
            g.saved ?? ''
          ].join(','))
        ].join('\n');
        if (typeof Blob !== 'undefined' && typeof URL !== 'undefined' && typeof document !== 'undefined' && URL.createObjectURL) {
          const blob = new Blob([rows], { type: 'text/csv;charset=utf-8' });
          const a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = `yuj_analytics_report_${new Date().toISOString().slice(0, 10)}.csv`;
          a.click();
          setTimeout(() => URL.revokeObjectURL(a.href), 2000);
        }
      }
      toast('Analytics CSV report exported.');
      return;
    }
    if (act === 'close-palette') return closeCommandPalette();
    if (act === 'toggle-theme') return toggleTheme();
    if (act === 'toggle-campaign-view') {
      state.campaignsViewMode = btn.dataset?.mode || 'grid';
      return render();
    }
    if (act === 'navigate') {
      closeModal();
      closeCommandPalette();
      navigate(target);
      return;
    }
    if (act === 'refresh') {
      await refreshAll();
      if (state.page === 'calendar' && !isDemo()) await loadCalendar();
      toast('Workspace data refreshed');
      return;
    }
    if (act === 'new-campaign') {
      closeCommandPalette();
      return newCampaignModal();
    }
    if (act === 'focus-campaign') {
      state.selectedCampaign = id;
      closeModal();
      closeCommandPalette();
      return navigate('planner');
    }
    if (act === 'review-tab') {
      state.reviewTab = btn.dataset?.tab || 'draft';
      return render();
    }
    if (act === 'analytics-metric') {
      state.analyticsMetricFilter = btn.dataset?.filter || 'all';
      return render();
    }
    if (act === 'analytics-period') {
      state.analyticsPeriod = btn.dataset?.period || '30';
      return render();
    }
    if (act === 'request-render') return renderRequestModal(id);
    if (act === 'caption-ideas') {
      const job = state.production.find(x => x.id === id);
      if (!job) return toast('Production job not found', 'error');
      let captions = [];
      if (isDemo()) {
        const slot = state.plans.flatMap(p => p.slots || []).find(s => s.id === job.slot_id);
        const topic = slot?.topic || 'Learn with YUJ';
        captions = [
          `${topic}. Explore the programme, ask questions, and grow together.`,
          `A practical look at ${topic.toLowerCase()}. Discover more with YUJ Foundation.`,
          `What does ${topic.toLowerCase()} mean to you? Join the community conversation.`
        ];
      } else {
        const ideas = await sendJSON(`/v1/production/jobs/${encodeURIComponent(job.id)}/caption-suggestions`, { mode: 'templates' });
        captions = ideas.captions || [];
      }
      state.captionSuggestions = captions;
      const draft = state.content.find(x => x.id === job.content_id);
      openModal('Deterministic Caption Suggestions', `
        <div class="notice info" style="margin-bottom:16px;">
          ${icon('shield')} Verified deterministic template suggestions, not ungrounded AI prompts.
        </div>
        <div class="form-stack">
          ${captions.map((caption, i) => `
            <div class="panel panel-pad">
              <span class="tag">Option ${i + 1}</span>
              <p style="font-size:15px; line-height:1.55; margin:8px 0 12px; white-space:pre-wrap;">${e(caption)}</p>
              ${draft?.status === 'draft' ? `
                <button type="button" class="btn btn-sm btn-soft" data-action="apply-caption" data-id="${e(draft.id)}" data-index="${i}">
                  Use for Draft Caption
                </button>
              ` : ''}
            </div>
          `).join('')}
        </div>
      `);
      return;
    }
    if (act === 'apply-caption') {
      const draft = state.content.find(x => x.id === id);
      if (!draft || draft.status !== 'draft') throw new Error('Only unapproved drafts may be edited.');
      const caption = state.captionSuggestions?.[Number(btn.dataset?.index)];
      if (!caption) throw new Error('Caption suggestion unavailable.');
      if (isDemo()) {
        return mutateDemo(d => {
          d.content.find(x => x.id === id).caption = caption;
        }, 'Caption applied to draft');
      }
      await sendJSON(`/v1/content/${encodeURIComponent(id)}`, { caption }, 'PATCH');
      closeModal();
      await refreshAll(true);
      toast('Suggestion applied. Review and approve draft separately.');
      return;
    }
    if (act === 'open-review') {
      closeCommandPalette();
      if (!isDemo()) {
        try {
          const [ver, sc] = await Promise.allSettled([
            gatewayFetch(`/api/v1/content/${encodeURIComponent(id)}/versions`),
            gatewayFetch('/api/v1/intelligence/score', { method: 'POST', body: JSON.stringify({ content_id: id }) })
          ]);
          if (ver.status === 'fulfilled' && ver.value) state.contentVersions[id] = ver.value;
          if (sc.status === 'fulfilled' && sc.value) state.contentScores[id] = sc.value;
        } catch {}
      }
      return reviewModal(id);
    }
    if (act === 'score-content') {
      const c = state.content.find(x => x.id === id);
      if (!c) return toast('Content draft not found', 'error');
      const res = isDemo()
        ? buildDemoQualityScore({ content: c, brand_id: c.brand })
        : await gatewayFetch('/api/v1/intelligence/score', { method: 'POST', body: JSON.stringify({ content_id: id }) });
      state.contentScores[id] = res;
      if ($('modalOverlay')?.classList.contains('open')) reviewModal(id);
      else render();
      toast(`Quality audit: ${res.overall_score}/100 (human approval still required)`);
      return;
    }
    if (act === 'edit-brand-profile') return brandProfileModal(id);
    if (act === 'new-brand') return newBrandModal();
    if (act === 'assistant-quick-prompt') {
      state.lastAssistantPrompt = btn.dataset?.prompt || '';
      const inp = $('aiAssistantPrompt');
      if (inp) inp.value = state.lastAssistantPrompt;
      return;
    }
    if (act === 'approve-strategy') {
      if (isDemo()) return toast('Strategy approved in Demo mode.');
      await gatewayFetch(`/api/v1/intelligence/strategies/${encodeURIComponent(id)}/approve`, { method: 'POST', body: '{}' });
      await refreshAll(true);
      toast('Marketing strategy approved.');
      return;
    }
    if (act === 'generate-recommendations') {
      if (isDemo()) {
        const l = computeDemoLearning(id);
        state.intelRecommendations = (l.recommendations || []).map((txt, idx) => ({
          id: `demo-rec-${idx}`, brand_id: id, category: 'topic_explore', title: 'Performance Insight', recommendation: txt, confidence_level: l.confidence_level || 'low', status: 'pending'
        }));
        return render();
      }
      state.intelRecommendations = await gatewayFetch(`/api/v1/intelligence/recommendations/generate?brand_id=${encodeURIComponent(id)}`, { method: 'POST', body: '{}' });
      render();
      toast(`Generated ${state.intelRecommendations.length} recommendation(s).`);
      return;
    }
    if (act === 'apply-recommendation' || act === 'dismiss-recommendation') {
      const actionType = act === 'apply-recommendation' ? 'apply' : 'dismiss';
      if (isDemo()) {
        const target = (state.intelRecommendations || []).find(r => r.id === id);
        if (target) target.status = actionType === 'apply' ? 'applied' : 'dismissed';
        return render();
      }
      await gatewayFetch(`/api/v1/intelligence/recommendations/${encodeURIComponent(id)}/action`, {
        method: 'POST',
        body: JSON.stringify({ action: actionType })
      });
      state.intelRecommendations = await gatewayFetch('/api/v1/intelligence/recommendations');
      render();
      toast(`Recommendation ${actionType === 'apply' ? 'applied' : 'dismissed'}.`);
      return;
    }
    if (act === 'run-approved-automation') {
      const readyIds = state.accounts.filter(a => a.ready && (a.brand === id || a.brand_id === id)).map(a => a.id);
      if (isDemo()) return toast('Demo mode: Level 3 scheduler runs only against Live approved posts.');
      assertAuthenticatedForWrite();
      const res = assertValidResponse(
        await gatewayFetch('/api/v1/intelligence/automation/run', {
          method: 'POST',
          body: JSON.stringify({ brand_id: id, account_ids: readyIds })
        }),
        'Automation run returned an empty response.'
      );
      await refreshAll(true);
      notifyScheduleResult(res, 'Level 3 scheduler');
      return;
    }
    if (act === 'switch-caption-style') {
      const st = btn.dataset?.style || 'educational';
      state.selectedCaptionStyle = st;
      if (state.activeCaptions?.variants) {
        const match = state.activeCaptions.variants.find(v => v.style === st);
        if (match && state.activeBrief) {
          state.activeBrief.caption_style = st;
          state.activeBrief.caption = match.caption;
          state.activeBrief.hook = match.hook || state.activeBrief.hook;
          state.activeBrief.cta = match.cta || state.activeBrief.cta;
        }
      }
      return render();
    }
    if (act === 'use-brief-variant') {
      const idx = Number(btn.dataset?.index);
      const variant = state.activeCaptions?.variants?.[idx];
      if (variant && state.activeBrief) {
        state.activeBrief.caption = variant.caption;
        state.activeBrief.caption_style = variant.style;
        state.selectedCaptionStyle = variant.style;
        render();
        toast(`Applied ${variant.style} caption to brief`);
      }
      return;
    }
    if (act === 'apply-best-time') {
      const inp = document.getElementById('scheduleAtInput');
      const val = el?.dataset?.time;
      if (inp && val) inp.value = val;
      return;
    }
    if (act === 'use-brief-for-image') {
      const brief = state.activeBrief;
      if (!brief) return toast('Generate a creative brief first', 'error');
      const promptText = [brief.visual_direction, brief.concept].filter(Boolean).join('. ');
      state.aiImagePrompt = promptText;
      const input = document.getElementById('aiImagePromptInput');
      if (input) input.value = promptText;
      toast('Loaded visual direction from active brief.');
      return;
    }
    if (act === 'send-generated-reel-review') {
      const reel = state.generatedReel;
      if (!reel?.asset?.id) return toast('Render a Reel first', 'error');
      const caption = state.activeBrief?.caption || state.aiImagePrompt || 'Image-to-Reel draft';
      if (isDemo()) {
        mutateDemo(d => {
          d.content.unshift({
            id: rid('draft'),
            brand: reel.asset.brand_id || state.intelBrand || 'yuj-foundation',
            caption,
            content_type: 'reel',
            media_id: reel.asset.id,
            preview_url: reel.asset.preview_url,
            status: 'draft',
            created_at: new Date().toISOString()
          });
        });
        toast('Generated Reel added to Review Queue (demo).');
        return navigate('reviews');
      }
      await sendJSON('/v1/content', {
        brand: reel.asset.brand_id || null,
        caption,
        content_type: 'reel',
        media_id: reel.asset.id
      }, 'POST');
      await refreshAll(true);
      toast('Generated Reel sent to Review Queue.');
      return navigate('reviews');
    }
    if (act === 'send-generated-image-review') {
      const gen = state.generatedImage;
      if (!gen?.asset?.id) return toast('Generate an image first', 'error');
      const caption = state.activeBrief?.caption || state.aiImagePrompt || 'AI-generated visual draft';
      if (isDemo()) {
        mutateDemo(d => {
          d.content.unshift({
            id: rid('draft'),
            brand: gen.asset.brand_id || state.intelBrand || 'yuj-foundation',
            caption,
            content_type: 'image',
            media_id: gen.asset.id,
            preview_url: gen.asset.preview_url,
            status: 'draft',
            created_at: new Date().toISOString()
          });
        });
        toast('Generated image added to Review Queue (demo).');
        return navigate('reviews');
      }
      await sendJSON('/v1/content', {
        brand: gen.asset.brand_id || null,
        caption,
        content_type: 'image',
        media_id: gen.asset.id
      }, 'POST');
      await refreshAll(true);
      toast('Generated image sent to Review Queue.');
      return navigate('reviews');
    }
    if (act === 'save-brief-draft') {
      const brief = state.activeBrief;
      if (!brief) return toast('Generate a creative brief first', 'error');
      if (isDemo()) {
        mutateDemo(d => {
          d.content.unshift({
            id: rid('draft'),
            brand: brief.brand_id,
            campaign_id: brief.campaign_id || state.selectedCampaign || null,
            caption: brief.caption,
            hashtags: brief.hashtags || [],
            content_type: brief.format_type || 'image',
            language: brief.language || 'en',
            alt_text: brief.on_screen_text?.[0] || brief.topic,
            creative_brief: brief,
            status: 'draft',
            current_version: 1,
            created_at: new Date().toISOString()
          });
        }, 'Creative brief saved as unapproved draft in Review Queue');
        return navigate('reviews');
      }
      await gatewayFetch('/api/v1/content', {
        method: 'POST',
        body: JSON.stringify({
          brand_id: brief.brand_id,
          campaign_id: brief.campaign_id || state.selectedCampaign || null,
          content_type: brief.format_type || 'image',
          caption: brief.caption,
          hashtags: brief.hashtags || [],
          alt_text: brief.on_screen_text?.[0] || brief.topic,
          language: brief.language || 'en',
          creative_brief: brief,
          intelligence_meta: { brief_id: brief.id, pillar: brief.content_pillar, caption_style: brief.caption_style }
        })
      });
      await refreshAll(true);
      toast('Brief saved as versioned Draft in Review Queue.');
      return navigate('reviews');
    }
    if (act === 'load-strategy-to-plan') {
      const strat = state.activeStrategy;
      if (!strat?.items?.length) return toast('Generate a strategy first', 'error');
      state.plannerBrand = strat.brand_id;
      state.plannerTopics = strat.items.slice(0, 7).map(x => x.topic).join('\n');
      render();
      toast('Loaded top 7 strategy topics into the Weekly Editorial Brief composer.');
      return;
    }
    if (act === 'brief-from-strategy') {
      const idx = Number(btn.dataset?.index);
      const item = state.activeStrategy?.items?.[idx];
      if (!item) return;
      state.intelBrand = state.activeStrategy.brand_id;
      state.briefFormat = item.recommended_format || 'reel';
      const payload = {
        brand_id: state.activeStrategy.brand_id,
        campaign_id: state.activeStrategy.campaign_id || state.selectedCampaign || null,
        format_type: item.recommended_format || 'reel',
        topic: item.topic,
        caption_style: state.selectedCaptionStyle || 'educational',
        marketing_objective: item.marketing_objective,
        content_pillar: item.pillar
      };
      if (isDemo()) {
        state.activeBrief = buildDemoBrief(payload);
        state.activeCaptions = buildDemoCaptions(payload);
      } else {
        const [bRes, cRes] = await Promise.all([
          gatewayFetch('/api/v1/intelligence/brief', { method: 'POST', body: JSON.stringify(payload) }),
          gatewayFetch('/api/v1/intelligence/captions', { method: 'POST', body: JSON.stringify(payload) })
        ]);
        state.activeBrief = bRes;
        state.activeCaptions = cRes;
      }
      return navigate('creative');
    }
    if (act === 'brief-from-slot') {
      const slot = state.plans.flatMap(p => p.slots || []).find(s => s.id === id);
      if (!slot) return toast('Editorial slot not found', 'error');
      state.intelBrand = slot.brand;
      const payload = {
        brand_id: slot.brand,
        campaign_id: slot.campaign_id,
        format_type: slot.recommended_format || 'image',
        topic: slot.topic,
        caption_style: 'educational'
      };
      if (isDemo()) {
        state.activeBrief = buildDemoBrief(payload);
        state.activeCaptions = buildDemoCaptions(payload);
      } else {
        const [bRes, cRes] = await Promise.all([
          gatewayFetch('/api/v1/intelligence/brief', { method: 'POST', body: JSON.stringify(payload) }),
          gatewayFetch('/api/v1/intelligence/captions', { method: 'POST', body: JSON.stringify(payload) })
        ]);
        state.activeBrief = bRes;
        state.activeCaptions = cRes;
      }
      return navigate('creative');
    }
    if (act === 'schedule') return scheduleModal(id);
    if (act === 'open-bulk-schedule') return bulkScheduleModal();
    if (act === 'upload-draft') return uploadModal();
    if (act === 'calendar-job') return jobModal(id);
    if (act === 'open-bulk-auto-queue') {
      return bulkScheduleModal();
    }
    if (act === 'apply-bulk-best-time') {
      const inp = document.getElementById('bulkStartAtInput');
      const val = btn.dataset?.time;
      if (inp && val) inp.value = val;
      return;
    }
    if (act === 'filter-inbox-platform') {
      state.inboxPlatform = btn.dataset?.platform || 'all';
      render();
      return;
    }
    if (act === 'copy-oauth-switch-link') {
      const plat = btn.dataset?.platform || 'instagram';
      if (isDemo()) return toast('OAuth link copying requires Live mode on backend.', 'info');
      const res = await gatewayFetch(`/api/v1/social/${encodeURIComponent(plat)}/oauth/start`, {
        method: 'POST',
        body: JSON.stringify({ brand_id: state.brandFilter !== 'all' ? state.brandFilter : null })
      });
      if (res?.authorization_url && typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(res.authorization_url);
        toast('OAuth link copied — paste it into an Incognito/private window to connect a 2nd account.');
      } else if (res?.authorization_url) {
        toast('OAuth URL ready: ' + res.authorization_url);
      }
      return;
    }
    if (act === 'connect-social-oauth') {
      const plat = btn.dataset?.platform || 'instagram';
      if (isDemo()) return toast(`${plat.toUpperCase()} official OAuth requires Live mode on backend.`, 'info');
      const res = await gatewayFetch(`/api/v1/social/${encodeURIComponent(plat)}/oauth/start`, {
        method: 'POST',
        body: JSON.stringify({ brand_id: state.brandFilter !== 'all' ? state.brandFilter : null })
      });
      if (res?.authorization_url && typeof window !== 'undefined' && window.location) {
        window.location.href = res.authorization_url;
      }
      return;
    }
    if (act === 'check-account-health') {
      const rep = await gatewayFetch(`/api/v1/accounts/${encodeURIComponent(id)}/health`);
      await refreshAll(true);
      toast(`${rep.platform.toUpperCase()} account health: ${rep.health_status}`);
      return;
    }
    if (act === 'refresh-account-token') {
      const res = await gatewayFetch(`/api/v1/accounts/${encodeURIComponent(id)}/refresh-token`, { method: 'POST', body: '{}' });
      await refreshAll(true);
      toast(`Token refreshed for ${res.platform || 'social'} account.`);
      return;
    }
    if (act === 'duplicate-content') {
      if (isDemo()) {
        return mutateDemo(d => {
          const src = d.content.find(c => c.id === id);
          if (src) {
            d.content.unshift({
              ...src,
              id: rid('draft'),
              status: 'draft',
              current_version: 1,
              created_at: new Date().toISOString()
            });
          }
        }, 'Content duplicated into new Draft');
      }
      await gatewayFetch(`/api/v1/content/${encodeURIComponent(id)}/duplicate`, { method: 'POST', body: '{}' });
      closeModal();
      await refreshAll(true);
      toast('Content duplicated into new Draft.');
      return;
    }
    if (act === 'request-changes') {
      if (typeof window === 'undefined' || !window.document) {
        if (isDemo()) {
          return mutateDemo(d => {
            const item = d.content.find(c => c.id === id);
            if (item) {
              item.status = 'changes_requested';
              item.rejection_reason = 'Changes requested by reviewer';
            }
          }, 'Revisions requested');
        }
      }
      openModal('Request Creative Revisions', `
        <form id="requestChangesForm" data-id="${e(id)}" class="form-stack">
          <label class="form-label">
            Revision Feedback
            <textarea name="comment" rows="3" required>Please refine copy and verify visual specs.</textarea>
          </label>
          <div class="form-actions">
            <button type="button" class="btn btn-subtle" data-close-modal>Cancel</button>
            <button type="submit" class="btn btn-primary">Send Feedback</button>
          </div>
        </form>
      `);
      return;
    }
    if (act === 'retry-job') {
      if (isDemo()) {
        return mutateDemo(d => {
          const j = d.jobs.find(x => x.id === id);
          if (j) {
            j.status = 'scheduled';
            j.error = null;
          }
        }, 'Publish job requeued');
      }
      await gatewayFetch(`/api/v1/jobs/${encodeURIComponent(id)}/retry`, { method: 'POST', body: '{}' });
      closeModal();
      await refreshAll(true);
      toast('Publish job requeued for worker execution.');
      return;
    }
    if (act === 'reconcile-job') {
      if (isDemo()) return toast('Demo jobs do not require live reconciliation.');
      assertAuthenticatedForWrite();
      const job = assertValidResponse(
        await gatewayFetch(`/api/v1/jobs/${encodeURIComponent(id)}/reconcile`, { method: 'POST', body: '{}' }),
        'Reconciliation returned an empty response.'
      );
      closeModal();
      await refreshAll(true);
      const jobStatus = String(job?.status || '').toUpperCase();
      if (jobStatus === 'PUBLISHED') {
        toast('Reconciliation confirmed: post is published.');
      } else if (jobStatus === 'UNCERTAIN') {
        toast(UNCERTAIN_PUBLISH_MESSAGE, 'warning');
      } else if (jobStatus === 'FAILED') {
        toast(`Reconciliation confirmed failure: ${job.error || 'Publish failed.'}`, 'error');
      } else {
        toast(`Reconciliation finished (status: ${jobStatus || 'unknown'}).`, 'warning');
      }
      return;
    }
    if (act === 'calendar-view-mode') {
      state.calendarViewMode = btn.dataset?.mode || 'month';
      return render();
    }
    if (act === 'calendar-month-prev' || act === 'calendar-month-next' || act === 'calendar-month-today') {
      if (act === 'calendar-month-today') {
        const now = new Date();
        state.calendarMonth = new Date(now.getFullYear(), now.getMonth(), 1);
        state.calendarSelectedDate = now;
      } else {
        const d = new Date(state.calendarMonth);
        d.setMonth(d.getMonth() + (act === 'calendar-month-prev' ? -1 : 1));
        state.calendarMonth = d;
      }
      state.calendarEntries = null;
      render();
      if (!isDemo()) await loadCalendar();
      return;
    }
    if (act === 'calendar-select-date') {
      const d = btn.dataset?.date;
      if (d) {
        state.calendarSelectedDate = new Date(d);
        return render();
      }
    }
    if (act === 'analytics-metric-tab') {
      state.analyticsMetricTab = btn.dataset?.tab || 'reach';
      return render();
    }
    if (act === 'analytics-platform-tab') {
      state.analyticsPlatformFilter = btn.dataset?.platform || 'all';
      return render();
    }
    if (act === 'analytics-period') {
      state.analyticsPeriodDays = Number(btn.dataset?.days || 30);
      return render();
    }
    if (act === 'analytics-sort') {
      const col = btn.dataset?.col || 'reach';
      if (state.analyticsSortCol === col) {
        state.analyticsSortDir = state.analyticsSortDir === 'desc' ? 'asc' : 'desc';
      } else {
        state.analyticsSortCol = col;
        state.analyticsSortDir = 'desc';
      }
      return render();
    }
    if (act === 'calendar-prev' || act === 'calendar-next' || act === 'calendar-today') {
      state.calendarStart = act === 'calendar-today' ? startWeek(new Date()) : addDays(state.calendarStart, act === 'calendar-prev' ? -7 : 7);
      state.calendarEntries = null;
      render();
      if (!isDemo()) await loadCalendar();
      return;
    }
    if (act === 'reset-demo') {
      if (!isDemo()) return;
      if (typeof confirm !== 'undefined' && !confirm('Reset illustrative data and restore fresh seed state?')) return;
      try {
        localStorage.removeItem(DEMO_KEY);
      } catch {}
      state.data = freshDemo();
      saveDemo();
      applyDemoData();
      state.selectedCampaign = '';
      await refreshAll();
      toast('Demo workspace reset to clean initial state');
      return;
    }
    if (act === 'saas-tab') {
      state.saasTab = btn.dataset?.tab || 'workspaces';
      return render();
    }
    if (act === 'open-workspace-switcher') return workspaceSwitcherModal();
    if (act === 'switch-workspace') {
      if (isDemo()) {
        state.workspaceId = id;
        applyDemoData();
        closeModal();
        render();
        toast('Switched active demo workspace');
        return;
      }
      const switched = await gatewayFetch(`/api/v1/workspaces/${encodeURIComponent(id)}/switch`, { method: 'POST' });
      state.workspaceId = switched?.id || id;
      if (typeof window !== 'undefined' && window.__yujSetWorkspaceId) window.__yujSetWorkspaceId(state.workspaceId);
      closeModal();
      await refreshAll(true);
      toast(`Switched workspace to ${switched?.name || id}`);
      return;
    }
    if (act === 'edit-member-perms') return memberPermissionsModal(id);
    if (act === 'revoke-invite') {
      if (isDemo()) {
        return mutateDemo(d => {
          const inv = (d.membersData?.invitations || []).find(i => i.id === id);
          if (inv) inv.status = 'revoked';
        }, 'Invitation revoked');
      }
      await gatewayFetch(`/api/v1/workspaces/invitations/${encodeURIComponent(id)}`, { method: 'DELETE' });
      await refreshAll(true);
      toast('Invitation revoked.');
      return;
    }
    if (act === 'checkout-tier') {
      const tier = btn.dataset?.tier || 'PRO';
      if (isDemo()) {
        toast(`Preview mode uses seeded ${tier} tier limits. In live mode, Stripe Checkout confirms payment before upgrading.`);
        return;
      }
      const res = await gatewayFetch('/api/v1/billing/checkout-session', {
        method: 'POST',
        body: JSON.stringify({
          target_tier: tier,
          success_url: window.location.origin + '/?checkout=success',
          cancel_url: window.location.origin + '/?checkout=cancelled'
        })
      });
      if (res?.checkout_url && typeof window !== 'undefined') window.location.assign(res.checkout_url);
      return;
    }
    if (act === 'revoke-review-link') {
      if (isDemo()) {
        return mutateDemo(d => {
          const lnk = (d.reviewLinks || []).find(r => r.id === id);
          if (lnk) lnk.revoked = true;
        }, 'Review link revoked');
      }
      await gatewayFetch(`/api/v1/agency/review-links/${encodeURIComponent(id)}`, { method: 'DELETE' });
      await refreshAll(true);
      toast('Client review link revoked.');
      return;
    }
    if (act === 'mark-notification-read') {
      if (isDemo()) {
        const n = (state.data?.notifications || []).find(x => x.id === id);
        if (n) n.read = true;
        applyDemoData();
        notificationsModal();
        render();
        return;
      }
      await gatewayFetch(`/api/v1/notifications/${encodeURIComponent(id)}/read`, { method: 'POST' });
      await refreshAll(true);
      notificationsModal();
      return;
    }
    if (act === 'mark-all-notifications-read') {
      if (isDemo()) {
        (state.data?.notifications || []).forEach(n => { n.read = true; });
        applyDemoData();
        notificationsModal();
        render();
        return;
      }
      await gatewayFetch('/api/v1/notifications/read-all', { method: 'POST' });
      await refreshAll(true);
      notificationsModal();
      return;
    }
    if (act === 'export-workspace-data') {
      const data = isDemo()
        ? { workspace: (state.workspaces || []).find(w => w.id === state.workspaceId), brands: state.brands, campaigns: state.campaigns, content: state.content, secrets_redacted: true }
        : await gatewayFetch('/api/v1/privacy/export');
      if (data && typeof document !== 'undefined') {
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `yuj-workspace-export-${state.workspaceId || 'data'}.json`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        toast('Workspace archive downloaded (OAuth tokens redacted).');
      }
      return;
    }
    if (act === 'delete-active-workspace') {
      if (isDemo()) {
        toast('Preview mode cannot delete the seeded demo workspace.', 'error');
        return;
      }
      if (typeof confirm !== 'undefined' && !confirm('Permanently delete the active workspace and all its brands and drafts?')) return;
      await gatewayFetch(`/api/v1/workspaces/${encodeURIComponent(state.workspaceId)}`, { method: 'DELETE' });
      state.workspaceId = '';
      await refreshAll(true);
      toast('Workspace deleted cleanly.');
      return;
    }
    if (act === 'open-delete-account') {
      openModal('Delete Account Permanently', `
        <form id="deleteAccountForm" class="form-stack">
          <div class="notice">${icon('alert')} Type <code>DELETE MY ACCOUNT</code> to permanently remove your user login and owned personal workspaces.</div>
          <label class="form-label" for="delConfirmPhrase">Confirmation Phrase <input id="delConfirmPhrase" name="confirm_phrase" required placeholder="DELETE MY ACCOUNT" /></label>
          <label class="form-label" for="delAcctPass">Current Password (if email account) <input id="delAcctPass" name="password" type="password" /></label>
          <div class="form-actions">
            <button type="button" class="btn btn-subtle" data-action="close-modal">Cancel</button>
            <button type="submit" class="btn btn-danger">Permanently Delete Account</button>
          </div>
        </form>
      `);
      return;
    }
    if (act === 'logout') return logout();
    if (act === 'suggest-topics') {
      const campaign = state.campaigns.find(c => c.id === state.selectedCampaign);
      if (!campaign) return toast('Create or select a campaign first', 'error');
      openModal('Suggest Topic Angles', `
        <form id="suggestTopicsForm" data-id="${e(campaign.id)}" class="form-stack">
          <label class="form-label">
            Broad Topic Angle
            <input type="text" name="topic" value="Life Education" minlength="3" required />
          </label>
          <div class="form-actions">
            <button type="button" class="btn btn-subtle" data-close-modal>Cancel</button>
            <button type="submit" class="btn btn-primary">Generate Ideas</button>
          </div>
        </form>
      `);
      return;
    }
    if (act === 'eco-validate-offer') {
      const validated = await gatewayFetch(`/api/v1/ecosystem/offers/${encodeURIComponent(id)}/validate`, { method: 'POST', body: '{}' });
      state.ecosystemOffers = (state.ecosystemOffers || []).map(o => o.id === id ? validated : o);
      await refreshAll(true);
      toast('Offer validated and offer.configured event emitted.');
      return;
    }
    if (act === 'eco-campaign-qr') {
      const sel = $('ecoQrCampaignSelect');
      const campId = sel?.value;
      if (!campId) return toast('Create a campaign first', 'error');
      state.ecosystemCampaignAttr = await gatewayFetch(`/api/v1/ecosystem/campaigns/${encodeURIComponent(campId)}/attribution`);
      render();
      toast('Campaign QR attribution generated.');
      return;
    }
    if (act === 'p2-handoff') {
      const h = await gatewayFetch('/api/v1/operations-os/handoffs/sales-pro', {
        method: 'POST',
        body: JSON.stringify({ crm_record_id: id, delivery_mode: 'realtime' }),
      });
      state.phase2Handoffs = [h, ...(state.phase2Handoffs || [])];
      render();
      toast('Lead handed off to Sales Pro (Appendix schema).');
      return;
    }
    if (act === 'eco-lifecycle-tab') {
      state.ecoLifecycleTab = btn.dataset.tab || 'startup_venture';
      render();
      return;
    }
    if (act === 'p3-role-tab') {
      const role = btn.dataset.role || 'marketing';
      state.phase3RoleView = role;
      if (!isDemo()) {
        state.phase3Dashboard = await gatewayFetch(`/api/v1/phase3/dashboards/${encodeURIComponent(role)}`);
      }
      render();
      return;
    }
    if (act === 'p2-escalate-tasks') {
      const res = await gatewayFetch('/api/v1/operations-os/field-tasks/escalate-overdue', { method: 'POST', body: '{}' });
      await refreshAll(true);
      toast(`Escalated ${res.escalated_count || 0} overdue field task(s).`);
      return;
    }
    if (act === 'p2-complete-task') {
      await gatewayFetch(`/api/v1/operations-os/field-tasks/${encodeURIComponent(id)}/transition`, {
        method: 'POST',
        body: JSON.stringify({ status: 'completed', outcome: 'Completed from dashboard' }),
      });
      await refreshAll(true);
      toast('Field task marked completed.');
      return;
    }
    if (act === 'eco-dlq-replay') {
      await gatewayFetch(`/api/v1/ecosystem/dlq/${encodeURIComponent(id)}/replay`, { method: 'POST', body: '{}' });
      await refreshAll(true);
      toast('Dead-letter event replayed.');
      return;
    }
    if (act === 'p2-enroll') {
      const updated = await gatewayFetch(`/api/v1/operations-os/lifecycle/${encodeURIComponent(id)}/transition`, {
        method: 'POST',
        body: JSON.stringify({ count_delta: 1 }),
      });
      state.phase2Lifecycle = (state.phase2Lifecycle || []).map(x => x.id === id ? updated : x);
      await refreshAll(true);
      toast(updated.ads_paused ? 'Batch seats full — ads auto-paused!' : 'Enrollment seat recorded.');
      return;
    }
    if (act === 'yt-comments') {
      const accountId = btn.dataset.account;
      const videoId = btn.dataset.video;
      if (!accountId || !videoId) return;
      const [commentsRes, analyticsRes] = await Promise.allSettled([
        gatewayFetch(`/api/v1/insights/youtube/${encodeURIComponent(accountId)}/${encodeURIComponent(videoId)}/comments`),
        gatewayFetch(`/api/v1/insights/youtube/${encodeURIComponent(accountId)}/${encodeURIComponent(videoId)}/analytics`),
      ]);
      const items = commentsRes.status === 'fulfilled' ? (commentsRes.value?.items || []) : [];
      const stats = analyticsRes.status === 'fulfilled' ? (analyticsRes.value || {}) : {};
      const statsRow = `
        <div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(110px,1fr)); gap:8px; margin-bottom:14px;">
          <div class="stat-card"><span class="muted">Views</span><strong>${e(stats.views ?? '—')}</strong></div>
          <div class="stat-card"><span class="muted">Shares</span><strong>${e(stats.shares ?? '—')}</strong></div>
          <div class="stat-card"><span class="muted">Subs Gained</span><strong>${e(stats.subscribersGained ?? '—')}</strong></div>
          <div class="stat-card"><span class="muted">Avg View %</span><strong>${stats.averageViewPercentage != null ? e(Number(stats.averageViewPercentage).toFixed(1) + '%') : '—'}</strong></div>
        </div>
      `;
      const commentsHtml = items.length
        ? items.map(c => `
            <div style="padding:10px; border:1px solid var(--border-subtle); border-radius:var(--radius-md); margin-bottom:8px;">
              <div style="display:flex; justify-content:space-between; gap:8px; font-size:12.5px;">
                <strong>${e(c.author || 'Viewer')}</strong>
                ${c.my_reply ? '<span class="tag good">Replied</span>' : `<span class="tag">${e(c.replies || 0)} replies</span>`}
              </div>
              <p style="margin:6px 0 8px; font-size:13px;">${e(c.text)}</p>
              <div style="display:flex; gap:8px; flex-wrap:wrap;">
                <input type="text" class="ig-new-brand-input" style="flex:1; min-width:160px;" placeholder="Write a reply..." data-yt-reply-input="${e(c.id)}" />
                <button type="button" class="btn btn-sm btn-subtle" data-action="yt-suggest-reply" data-account="${e(accountId)}" data-video="${e(videoId)}" data-parent="${e(c.id)}" data-comment="${e(c.text)}">AI Suggest Reply</button>
                <button type="button" class="btn btn-sm btn-primary" data-action="yt-reply" data-account="${e(accountId)}" data-parent="${e(c.id)}">Reply</button>
              </div>
            </div>
          `).join('')
        : '<p class="muted">No comments found on this video yet.</p>';
      openModal('YouTube Comments & Analytics', `${statsRow}${commentsHtml}`);
      return;
    }
    if (act === 'yt-suggest-reply') {
      const accountId = btn.dataset.account;
      const videoId = btn.dataset.video;
      const parentId = btn.dataset.parent;
      const commentText = btn.dataset.comment || '';
      const res = await gatewayFetch(`/api/v1/insights/youtube/${encodeURIComponent(accountId)}/${encodeURIComponent(videoId)}/suggest-reply`, {
        method: 'POST',
        body: JSON.stringify({ comment_text: commentText }),
      });
      const input = document.querySelector(`[data-yt-reply-input="${CSS.escape(parentId)}"]`);
      if (input && res?.suggested_reply) input.value = res.suggested_reply;
      toast('AI reply suggestion inserted.');
      return;
    }
    if (act === 'yt-reply') {
      const accountId = btn.dataset.account;
      const parentId = btn.dataset.parent;
      const input = document.querySelector(`[data-yt-reply-input="${CSS.escape(parentId)}"]`);
      const text = input?.value?.trim();
      if (!text) return toast('Enter a reply first', 'error');
      await sendJSON(`/v1/insights/youtube/${encodeURIComponent(accountId)}/comments/${encodeURIComponent(parentId)}/reply`, { text });
      if (input) input.value = '';
      toast('YouTube reply posted.');
      return;
    }
    if (act === 'approve') {
      const c = state.content.find(x => x.id === id);
      if (!c || !['draft', 'in_review'].includes(String(c.status).toLowerCase())) return toast('Only draft content can be approved', 'error');
      if (typeof confirm !== 'undefined' && !confirm('Approve this creative for publishing? Verify imagery, factual claims, and copy first.')) return;
      if (isDemo()) {
        return mutateDemo(d => {
          const item = d.content.find(x => x.id === id);
          if (item) {
            item.status = 'approved';
            item.approved_at = new Date().toISOString();
            item.approved_by = state.user;
          }
        }, 'Creative approved by human reviewer');
      }
      const res = assertValidResponse(
        await sendJSON(`/v1/content/${encodeURIComponent(id)}/approve`, { approver: state.user }),
        'Approval failed: empty server response.'
      );
      const effectiveStatus = String(res.content?.status || res.status || '').toLowerCase();
      if (effectiveStatus && !['approved', 'success'].includes(effectiveStatus)) {
        throw new ApiError('INVALID_RESPONSE', `Unexpected approval status: ${res.content?.status || res.status}`);
      }
      if (res.content) {
        state.content = state.content.map(item => item.id === id ? { ...item, ...res.content, status: 'approved' } : item);
      }
      closeModal();
      await refreshAll(true);
      toast('Creative successfully approved by human reviewer.');
      return;
    }
    if (act === 'reject') {
      const c = state.content.find(x => x.id === id);
      if (!c || !['draft', 'in_review'].includes(String(c.status).toLowerCase())) return toast('Only draft content can be rejected', 'error');
      openModal('Reject Creative', `
        <form id="rejectForm" data-id="${e(id)}" class="form-stack">
          <label class="form-label">
            Rejection Reason
            <textarea name="reason" rows="3" required>Needs revision</textarea>
          </label>
          <div class="form-actions">
            <button type="button" class="btn btn-subtle" data-close-modal>Cancel</button>
            <button type="submit" class="btn btn-danger">Reject Draft</button>
          </div>
        </form>
      `);
      return;
    }
    if (act === 'campaign-transition') {
      const c = state.campaigns.find(x => x.id === id);
      if (!c) return;
      const status = btn.dataset?.status;
      if (status === 'paused' && typeof confirm !== 'undefined' && !confirm('Pause this campaign? Queued posts will be held. In-flight dispatches must settle.')) return;
      if (isDemo()) {
        return mutateDemo(d => {
          const camp = d.campaigns.find(x => x.id === id);
          if (camp) camp.status = status;
          if (status === 'paused') {
            d.jobs.filter(j => j.campaign_id === id && j.status === 'scheduled').forEach(j => { j.status = 'held'; });
          }
        }, `Campaign ${status}`);
      }
      assertValidResponse(
        await sendJSON(`/v1/campaigns/${encodeURIComponent(id)}/transition`, { status, actor: state.user }),
        'Campaign transition failed: empty server response.'
      );
      await refreshAll(true);
      toast(`Campaign status updated to ${status}.`);
      return;
    }
  } catch (err) {
    notifyActionError(err);
  } finally {
    if (isMutating) {
      state.busy = false;
      if (hadDisabledProp) btn.disabled = prevDisabled;
    }
  }
}

const _brandEnsureInFlight = {};

async function ensureLiveWorkspaceBrandId(requestedBrandId) {
  if (requestedBrandId && requestedBrandId !== 'default') return requestedBrandId;
  if (Array.isArray(state.brands) && state.brands.length) return state.brands[0].id;

  const wksKey = state.workspaceId || '_default';
  if (!_brandEnsureInFlight[wksKey]) {
    _brandEnsureInFlight[wksKey] = (async () => {
      const existing = await gatewayFetch('/api/v1/brands');
      if (Array.isArray(existing) && existing.length) {
        state.brands = existing;
        return existing[0].id;
      }
      try {
        const createdBrand = await gatewayFetch('/api/v1/brands', {
          method: 'POST',
          body: JSON.stringify({ name: 'Workspace Brand', description: 'Default workspace brand' })
        });
        if (createdBrand?.id) {
          state.brands = [createdBrand];
          return createdBrand.id;
        }
      } catch (err) {
        const msg = String(err?.message || '').toLowerCase();
        if (!msg.includes('already exists')) throw err;
        const refreshed = await gatewayFetch('/api/v1/brands');
        if (Array.isArray(refreshed) && refreshed.length) {
          state.brands = refreshed;
          const match = refreshed.find(b => b.slug === 'workspace-brand') || refreshed[0];
          return match.id;
        }
      }
      return requestedBrandId;
    })().finally(() => {
      delete _brandEnsureInFlight[wksKey];
    });
  }
  return _brandEnsureInFlight[wksKey];
}

async function handleForm(form) {
  if (!form || state.busy) return;
  state.busy = true;
  const submitButtons = typeof form.querySelectorAll === 'function'
    ? Array.from(form.querySelectorAll('button[type="submit"], input[type="submit"]') || [])
    : [];
  const prevButtonStates = submitButtons.map(b => [b, Boolean(b.disabled)]);
  submitButtons.forEach(b => { b.disabled = true; });
  const fd = new FormData(form);
  const obj = Object.fromEntries(fd.entries());

  try {
    if (!isDemo() && form.id !== 'signInModalForm') assertAuthenticatedForWrite();

    if (form.id === 'signInModalForm') {
      const mode = String(obj.auth_mode || 'operator');
      const password = String(obj.password || '');
      let ses;
      if (mode === 'operator') {
        ses = await gatewayFetch('/api/login', {
          method: 'POST',
          body: JSON.stringify({ password })
        });
      } else if (mode === 'register') {
        ses = await gatewayFetch('/api/auth/register', {
          method: 'POST',
          body: JSON.stringify({
            email: String(obj.email || '').trim(),
            password,
            full_name: String(obj.full_name || '').trim() || 'Workspace Owner'
          })
        });
      } else {
        ses = await gatewayFetch('/api/auth/login', {
          method: 'POST',
          body: JSON.stringify({
            email: String(obj.email || '').trim(),
            password
          })
        });
      }
      state.csrf = ses?.csrf || '';
      state.workspaceId = ses?.workspace_id || '';
      state.role = ses?.role || 'OWNER';
      state.user = ses?.user || state.user;
      state.authExpired = false;
      if (typeof window !== 'undefined' && window.__yujSyncAuth) {
        window.__yujSyncAuth(state.csrf, env.mode, true, state.workspaceId);
      }
      closeModal();
      await refreshAll(true);
      toast('Signed in to live workspace.');
      return;
    }
    if (form.id === 'newBrandForm') {
      const profile = {
        identity_summary: String(obj.identity_summary || '').trim(),
        target_audience: String(obj.target_audience || '').trim(),
        industry: String(obj.industry || '').trim(),
        brand_voice: String(obj.brand_voice || '').trim(),
        preferred_language: obj.preferred_language || 'en'
      };
      if (isDemo()) {
        const id = String(obj.name || 'brand').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || rid('brand');
        mutateDemo(d => {
          d.brands = d.brands || [];
          d.brands.push({ id, slug: id, name: String(obj.name).trim(), description: profile.identity_summary, approval_required: true, timezone: 'Asia/Kolkata', profile: { ...profile, configured: true, content_pillars: [], products_services: [], competitors: [], brand_colors: ['#F28C45', '#171A20'] } });
        }, 'Brand intelligence profile created');
        return;
      }
      await gatewayFetch('/api/v1/brands', { method: 'POST', body: JSON.stringify({ name: String(obj.name).trim(), description: profile.identity_summary, profile }) });
      closeModal();
      await refreshAll(true);
      toast('Brand created with isolated profile.');
      return;
    }

    if (form.id === 'brandProfileForm') {
      const brandId = form.dataset?.brandId;
      const splitLines = v => String(v || '').split(/[\r\n,]+/).map(x => x.trim()).filter(Boolean);
      const approvalRequired = !!obj.approval_required;
      const preferredCategories = splitLines(obj.preferred_categories);
      const profilePayload = {
        identity_summary: String(obj.identity_summary || '').trim(),
        target_audience: String(obj.target_audience || '').trim(),
        industry: String(obj.industry || '').trim(),
        brand_voice: String(obj.brand_voice || '').trim(),
        tone_guidelines: String(obj.tone_guidelines || '').trim(),
        content_pillars: splitLines(obj.content_pillars),
        products_services: splitLines(obj.products_services),
        competitors: splitLines(obj.competitors),
        visual_identity: String(obj.visual_identity || '').trim(),
        brand_colors: splitLines(obj.brand_colors),
        logo_url: String(obj.logo_url || '').trim() || null,
        content_restrictions: String(obj.content_restrictions || '').trim(),
        preferred_language: obj.preferred_language || 'en',
        unique_selling_propositions: String(obj.unique_selling_propositions || '').split(/\r?\n/).map(x => x.trim()).filter(Boolean),
        brand_guidelines: String(obj.brand_guidelines || '').trim(),
        positioning: String(obj.positioning || '').trim(),
        geographic_market: String(obj.geographic_market || '').trim(),
        customer_personas: splitLines(obj.customer_personas),
        marketing_objectives: splitLines(obj.marketing_objectives)
      };
      if (isDemo()) {
        return mutateDemo(d => {
          const target = (d.brands || []).find(b => b.id === brandId || b.slug === brandId);
          if (target) {
            target.approval_required = approvalRequired;
            target.preferred_categories = preferredCategories;
            target.profile = { ...(target.profile || {}), ...profilePayload, configured: true };
          }
        }, 'Brand profile & settings saved (strictly isolated)');
      }
      await gatewayFetch(`/api/v1/brands/${encodeURIComponent(brandId)}`, {
        method: 'PATCH',
        body: JSON.stringify({ approval_required: approvalRequired, preferred_categories: preferredCategories, profile: profilePayload })
      });
      closeModal();
      await refreshAll(true);
      toast('Brand settings & intelligence profile saved.');
      return;
    }

    if (form.id === 'aiAssistantForm') {
      const brandId = form.dataset?.brandId || null;
      const promptTxt = String(obj.prompt || '').trim();
      state.lastAssistantPrompt = promptTxt;
      if (isDemo()) {
        const l = computeDemoLearning(brandId);
        state.assistantResult = {
          detected_intent: 'demo_intelligence',
          action_taken: 'advisory_only',
          estimated_tokens: 180,
          summary: `Demo Assistant grounded in ${brandName(brandId)}: confidence is '${l.confidence_level || 'low'}'. ${l.recommendations?.[0] || ''}`
        };
        return render();
      }
      state.assistantResult = await gatewayFetch('/api/v1/intelligence/assistant', {
        method: 'POST',
        body: JSON.stringify({ prompt: promptTxt, brand_id: brandId, execute_action: !!obj.execute_action })
      });
      await refreshAll(true);
      render();
      toast('AI Assistant response ready.');
      return;
    }

    if (form.id === 'automationPolicyForm') {
      const brandId = form.dataset?.brandId;
      const policy = {
        automation_level: Number(obj.automation_level || 2),
        min_quality_score: Number(obj.min_quality_score || 0),
        daily_post_cap: Number(obj.daily_post_cap || 3),
        allowed_platforms: ['instagram', 'facebook', 'linkedin', 'youtube'],
        require_human_strategy_approval: !!obj.require_human_strategy_approval
      };
      if (isDemo()) {
        return mutateDemo(d => {
          const b = (d.brands || []).find(x => x.id === brandId || x.slug === brandId);
          if (b) b.profile = { ...(b.profile || {}), automation_level: policy.automation_level, automation_policy: policy };
        }, `Saved Level ${policy.automation_level} automation policy`);
      }
      await gatewayFetch(`/api/v1/intelligence/automation/${encodeURIComponent(brandId)}`, {
        method: 'PUT',
        body: JSON.stringify(policy)
      });
      await refreshAll(true);
      render();
      toast(`Automation Level ${policy.automation_level} saved.`);
      return;
    }

    if (form.id === 'competitorForm') {
      const brandId = form.dataset?.brandId;
      const themes = String(obj.content_themes || '').split(',').map(x => x.trim()).filter(Boolean);
      if (isDemo()) {
        state.intelDashboard = state.intelDashboard || { competitor_intelligence: { benchmarks: [], content_opportunities: [] } };
        state.intelDashboard.competitor_intelligence.benchmarks.unshift({
          competitor_name: obj.competitor_name, platform: 'instagram', content_themes: themes, source_type: 'operator_observed'
        });
        return render();
      }
      await gatewayFetch('/api/v1/intelligence/competitors', {
        method: 'POST',
        body: JSON.stringify({ brand_id: brandId, competitor_name: String(obj.competitor_name).trim(), handle: String(obj.handle || '').trim(), content_themes: themes })
      });
      state.intelDashboard = await gatewayFetch(`/api/v1/intelligence/dashboard?brand_id=${encodeURIComponent(brandId)}`);
      render();
      toast('Public competitor benchmark added.');
      return;
    }

    if (form.id === 'strategyGeneratorForm') {
      const payload = {
        brand_id: obj.brand_id,
        campaign_id: obj.campaign_id || null,
        horizon: obj.horizon || 'monthly',
        objective: obj.objective || 'awareness',
        focus_topic: String(obj.focus_topic || '').trim() || null
      };
      if (isDemo()) {
        state.activeStrategy = buildDemoStrategy(payload);
        render();
        toast(`Generated ${payload.horizon} strategy for ${state.activeStrategy.brand_name}.`);
        return;
      }
      const resolvedBrandId = await ensureLiveWorkspaceBrandId(payload.brand_id);
      if (resolvedBrandId) {
        payload.brand_id = resolvedBrandId;
        state.intelBrand = resolvedBrandId;
      }
      state.activeStrategy = await gatewayFetch('/api/v1/intelligence/strategy', { method: 'POST', body: JSON.stringify(payload) });
      render();
      toast(`Generated ${payload.horizon} strategy via Intelligence Engine.`);
      return;
    }

    if (form.id === 'creativeBriefForm') {
      const facts = String(obj.verified_facts || '').split(/\r?\n/).map(x => x.trim()).filter(Boolean);
      const payload = {
        brand_id: obj.brand_id,
        campaign_id: obj.campaign_id || null,
        format_type: obj.format_type || 'reel',
        topic: String(obj.topic || '').trim(),
        caption_style: obj.caption_style || state.selectedCaptionStyle || 'educational',
        language: obj.language || null,
        verified_facts: facts
      };
      state.intelBrand = payload.brand_id;
      state.briefFormat = payload.format_type;
      state.briefLanguage = obj.language || '';
      if (isDemo()) {
        state.activeBrief = buildDemoBrief(payload);
        state.activeCaptions = buildDemoCaptions(payload);
        render();
        toast('Creative brief & 7 caption styles generated (draft only).');
        return;
      }
      const resolvedBrandId = await ensureLiveWorkspaceBrandId(payload.brand_id);
      if (resolvedBrandId) {
        payload.brand_id = resolvedBrandId;
        state.intelBrand = resolvedBrandId;
      }
      const [briefRes, capRes] = await Promise.all([
        gatewayFetch('/api/v1/intelligence/brief', { method: 'POST', body: JSON.stringify(payload) }),
        gatewayFetch('/api/v1/intelligence/captions', { method: 'POST', body: JSON.stringify(payload) })
      ]);
      state.activeBrief = briefRes;
      state.activeCaptions = capRes;
      render();
      toast('Creative brief & 7 caption styles ready to review and save as draft.');
      return;
    }

    if (form.id === 'campaignForm') {
      const brands = fd.getAll('brands');
      if (!brands.length) throw new Error('Select at least one brand');
      const slug = String(obj.name || '').toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 65);
      const id = `${slug}-${Date.now().toString(36)}`;
      const payload = { id, name: String(obj.name || '').trim(), objective: obj.objective, brands, created_by: state.user };

      if (isDemo()) {
        mutateDemo(d => {
          d.campaigns.unshift({ ...payload, status: 'draft', created_at: new Date().toISOString(), version: 1 });
        }, 'Campaign created as draft');
        state.selectedCampaign = id;
        return;
      }
      const result = await sendJSON('/v1/campaigns', payload);
      state.selectedCampaign = result.id;
      closeModal();
      await refreshAll(true);
      toast('Campaign created as draft.');
      return;
    }

    if (form.id === 'weeklyPlanForm') {
      const topics = String(obj.topics).split(/\r?\n/).map(x => x.trim()).filter(Boolean);
      if (topics.length < 1 || topics.length > 7) throw new Error('Enter 1–7 topic lines');
      if (topics.some(x => x.length > 180)) throw new Error('Each topic must be at most 180 characters');
      const payload = {
        campaign_id: obj.campaign_id,
        request_key: rid('weekly'),
        created_by: state.user,
        week_start: obj.week_start,
        timezone: 'Asia/Kolkata',
        lines: [{ brand: obj.brand, platform: obj.platform, topics }]
      };

      if (isDemo()) {
        mutateDemo(d => {
          const id = rid('plan');
          d.plans.unshift({
            id,
            campaign_id: obj.campaign_id,
            start_date: obj.week_start,
            timezone: 'Asia/Kolkata',
            created_at: new Date().toISOString(),
            slots: topics.map((topic, i) => ({
              id: rid('slot'),
              campaign_id: obj.campaign_id,
              brand: obj.brand,
              platform: obj.platform,
              topic,
              state: 'proposed',
              scheduled_at: new Date(`${obj.week_start}T11:00:00+05:30`).toISOString(),
              evidence: 'editorial_slot_brief',
              position: i
            }))
          });
        }, `${topics.length} editorial slot(s) saved`);
        state.plannerTopics = '';
        return;
      }
      await sendJSON('/v1/plans/weekly', payload);
      state.plannerTopics = '';
      await refreshAll(true);
      toast(`${topics.length} editorial slots saved to plan.`);
      return;
    }

    if (form.id === 'productionForm') {
      const slotId = form.dataset?.slotId;
      const slot = state.plans.flatMap(p => p.slots || []).find(s => s.id === slotId);
      if (!slot) throw new Error('Plan slot not found');
      const facts = String(obj.facts || '').split(/\r?\n/).map(s => s.trim()).filter(Boolean);
      if (!facts.length || facts.length > 6 || facts.some(x => x.length > 280)) {
        throw new Error('Supply 1–6 human-verified facts, up to 280 characters each.');
      }
      if (fd.has('auto_schedule') && !obj.account) {
        throw new Error('Choose an eligible account to enable post-approval scheduling');
      }
      const [width, height] = (obj.size || '1080x1350').split('x').map(Number);
      const payload = {
        request_key: rid('render'),
        audience: String(obj.audience || '').trim(),
        facts,
        cta: obj.cta || 'Learn more',
        language: obj.language,
        tone: obj.tone,
        template_id: obj.template_id?.trim() || null,
        width,
        height,
        account_ids: obj.account ? [obj.account] : [],
        schedule_after_approval: fd.has('auto_schedule')
      };

      if (isDemo()) {
        mutateDemo(d => {
          const prod = {
            id: rid('prod'),
            slot_id: slotId,
            campaign_id: slot.campaign_id,
            brand: slot.brand,
            platform: slot.platform,
            engine: 'yuj-design',
            generation_id: rid('gen'),
            status: 'imported',
            content_id: rid('draft'),
            variant_id: 'default',
            created_at: new Date().toISOString()
          };
          d.production.unshift(prod);
          d.content.unshift({
            id: prod.content_id,
            brand: slot.brand,
            campaign_id: slot.campaign_id,
            caption: `${slot.topic}. ${payload.cta}.`,
            content_type: 'image',
            media_id: 'demo-' + Date.now(),
            status: 'draft',
            created_at: new Date().toISOString(),
            preview_url: slot.brand === 'yuj-foundation' ? 'assets/engine15-sample.png' : ''
          });
        }, 'Simulated Engine15 render imported as draft');
        return;
      }
      await sendJSON(`/v1/production/slots/${encodeURIComponent(slotId)}`, payload);
      closeModal();
      await refreshAll(true);
      toast('Renderer request queued. A draft will appear in Review Queue.');
      return;
    }

    if (form.id === 'reviewForm') {
      const id = form.dataset?.id;
      const c = state.content.find(c => c.id === id);
      if (!c || (c.status !== 'draft' && c.status !== 'changes_requested')) throw new Error('Only editable drafts may be saved');
      const tagsRaw = String(obj.hashtags || '').trim();
      const hashtags = tagsRaw ? tagsRaw.split(/[\s,]+/).filter(Boolean).map(t => t.startsWith('#') ? t : `#${t}`) : c.hashtags;
      const updatedBrief = c.creative_brief ? {
        ...c.creative_brief,
        concept: obj.brief_concept !== undefined ? String(obj.brief_concept).trim() : c.creative_brief.concept,
        hook: obj.brief_hook !== undefined ? String(obj.brief_hook).trim() : c.creative_brief.hook,
        visual_direction: obj.brief_visual_direction !== undefined ? String(obj.brief_visual_direction).trim() : c.creative_brief.visual_direction,
        cta: obj.brief_cta !== undefined ? String(obj.brief_cta).trim() : c.creative_brief.cta,
        caption: String(obj.caption).trim(),
        hashtags
      } : undefined;
      const patch = {
        content_type: obj.content_type || c.content_type || 'image',
        category: obj.category || c.category || 'campaign_creative',
        caption: String(obj.caption).trim(),
        hashtags,
        alt_text: String(obj.alt_text || '').trim() || null,
        ...(updatedBrief ? { creative_brief: updatedBrief } : {})
      };

      if (isDemo()) {
        return mutateDemo(d => {
          const item = d.content.find(c => c.id === id);
          if (item) {
            Object.assign(item, patch);
            item.status = 'draft';
            item.current_version = (item.current_version || 1) + 1;
          }
        }, 'New draft version saved');
      }
      await sendJSON(`/v1/content/${encodeURIComponent(id)}`, patch, 'PATCH');
      closeModal();
      await refreshAll(true);
      toast('New draft version saved (prior approval cleared).');
      return;
    }

    if (form.id === 'imageToReelForm') {
      const mediaAssetId = String(obj.media_asset_id || '').trim();
      if (!mediaAssetId) throw new Error('Enter a source image Asset ID first');
      if (isDemo()) {
        state.generatedReel = {
          dimensions: '1080x1920',
          duration_seconds: Number(obj.duration_seconds || 6),
          motion: obj.motion || 'zoom_in',
          asset: { id: rid('ast'), preview_url: 'assets/engine15-sample.png', brand_id: state.intelBrand || null }
        };
        render();
        return toast('Demo preview: 9:16 Reel rendered.');
      }
      const btn = document.getElementById('imageToReelBtn');
      if (btn) { btn.disabled = true; btn.textContent = 'Rendering MP4...'; }
      try {
        const res = await gatewayFetch('/api/v1/creative/image-to-reel', {
          method: 'POST',
          body: JSON.stringify({
            media_asset_id: mediaAssetId,
            hook_text: String(obj.hook_text || '').trim(),
            cta_text: String(obj.cta_text || '').trim(),
            duration_seconds: Number(obj.duration_seconds || 6),
            motion: obj.motion || 'zoom_in',
            brand_id: state.intelBrand || null
          })
        });
        state.generatedReel = res;
        render();
        toast(`Rendered ${res.dimensions} MP4 Reel (${res.asset?.id || ''}).`);
      } finally {
        if (btn) { btn.disabled = false; }
      }
      return;
    }

    if (form.id === 'aiImageGenerateForm') {
      const prompt = String(obj.prompt || '').trim();
      state.aiImagePrompt = prompt;
      if (!prompt) throw new Error('Enter an image prompt first');
      if (isDemo()) {
        state.generatedImage = {
          preset: obj.preset || 'instagram_portrait',
          dimensions: '1080x1350',
          provider: obj.provider === 'gemini' ? 'gemini' : 'pollinations',
          asset: { id: rid('ast'), preview_url: 'assets/engine15-sample.png', brand_id: obj.brand_id || null }
        };
        render();
        return toast('Demo preview: AI image generated.');
      }
      const btn = document.getElementById('aiImageGenerateBtn');
      if (btn) { btn.disabled = true; btn.textContent = 'Generating...'; }
      try {
        const res = await gatewayFetch('/api/v1/creative/generate-image', {
          method: 'POST',
          body: JSON.stringify({
            prompt,
            preset: obj.preset || 'instagram_portrait',
            style: obj.style || 'editorial',
            brand_id: obj.brand_id || null,
            provider: obj.provider || 'auto'
          })
        });
        state.generatedImage = res;
        if (res?.asset?.id && res?.asset?.preview_url) {
          state.media.set(res.asset.id, res.asset.preview_url);
        }
        render();
        toast(`Generated ${res.dimensions} image via ${res.provider} (${res.asset?.id || ''}).`);
      } finally {
        if (btn) { btn.disabled = false; }
      }
      return;
    }

    if (form.id === 'creativeSlidesForm') {
      const title = String(obj.title || '').trim();
      const slides = String(obj.slides_text || '').split(/\r?\n/).map(s => s.trim()).filter(Boolean);
      if (isDemo()) {
        return toast(`Demo preview: generated ${slides.length >= 2 ? slides.length + ' carousel slides' : '1280x720 thumbnail'} for "${title}".`);
      }
      if (slides.length >= 2) {
        const res = await gatewayFetch('/api/v1/creative/carousel-slides', {
          method: 'POST',
          body: JSON.stringify({ brand_id: obj.brand_id || null, title, slides, preset: obj.preset || 'instagram_portrait' })
        });
        toast(`Generated ${res.slide_count} branded carousel slide assets (${res.dimensions}).`);
      } else {
        const res = await gatewayFetch('/api/v1/creative/thumbnail', {
          method: 'POST',
          body: JSON.stringify({ brand_id: obj.brand_id || null, title, subtitle: slides[0] || '' })
        });
        toast(`Generated thumbnail asset ${res.asset?.id || ''} (${res.dimensions}).`);
      }
      await refreshAll(true);
      return;
    }

    if (form.id === 'creativeResizeForm') {
      if (isDemo()) return toast(`Demo preview: resized asset for ${obj.preset}.`);
      const res = await gatewayFetch('/api/v1/creative/transform-image', {
        method: 'POST',
        body: JSON.stringify({
          media_asset_id: String(obj.media_asset_id || '').trim(),
          preset: obj.preset || 'instagram_portrait',
          headline_overlay: String(obj.headline_overlay || '').trim() || null
        })
      });
      await refreshAll(true);
      toast(`Resized asset saved (${res.dimensions}): ${res.asset?.id || ''}`);
      return;
    }

    if (form.id === 'bulkScheduleForm') {
      const contentIds = fd.getAll('content_ids');
      const accountIds = fd.getAll('account_ids');
      if (!contentIds.length || !accountIds.length) throw new Error('Select at least one approved post and one target account');
      const baseMs = new Date(obj.start_at).getTime();
      const gapMs = Math.max(1, Number(obj.interval_hours || 24)) * 3600000;
      if (!Number.isFinite(baseMs) || baseMs < Date.now() + 10000) throw new Error('Start time must be in the future');
      const items = contentIds.map((cid, idx) => ({
        content_id: cid,
        account_ids: accountIds,
        scheduled_at: new Date(baseMs + idx * gapMs).toISOString(),
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Kolkata'
      }));
      if (isDemo()) {
        return mutateDemo(d => {
          items.forEach(entry => {
            entry.account_ids.forEach(accId => {
              const acc = d.accounts.find(a => a.id === accId);
              d.jobs.unshift({
                id: rid('post'),
                content_id: entry.content_id,
                account_id: accId,
                platform: acc?.platform || 'instagram',
                status: 'scheduled',
                run_at: entry.scheduled_at,
                created_at: new Date().toISOString()
              });
            });
          });
        }, `Bulk scheduled ${items.length} content item(s)`);
      }
      const res = assertValidResponse(
        await gatewayFetch('/api/v1/calendar/bulk-schedule', {
          method: 'POST',
          body: JSON.stringify({ items })
        }),
        'Bulk scheduling returned an empty response.'
      );
      closeModal();
      await refreshAll(true);
      if (state.page === 'calendar') await loadCalendar();
      notifyScheduleResult(res, 'Bulk scheduling');
      return;
    }

    if (form.id === 'scheduleForm') {
      const id = form.dataset?.id;
      const accounts = fd.getAll('account_ids');
      if (!accounts.length) throw new Error('Choose one or more target accounts');
      const when = new Date(obj.scheduled_at);
      if (!Number.isFinite(when.getTime()) || when.getTime() < Date.now() + 10000) {
        throw new Error('Select a future local date and time');
      }
      const payload = { account_ids: accounts, scheduled_at: when.toISOString() };

      if (isDemo()) {
        return mutateDemo(d => {
          accounts.forEach(account => {
            const acc = d.accounts.find(a => a.id === account);
            d.jobs.unshift({
              id: rid('post'),
              content_id: id,
              campaign_id: d.content.find(c => c.id === id)?.campaign_id,
              account_id: account,
              platform: acc?.platform || 'instagram',
              status: 'scheduled',
              run_at: when.toISOString(),
              created_at: new Date().toISOString(),
              snapshot_type: 'image'
            });
          });
        }, 'Approved creative scheduled for publishing');
      }
      const res = assertValidResponse(
        await sendJSON(`/v1/content/${encodeURIComponent(id)}/schedule`, payload),
        'Scheduling returned an empty response.'
      );
      closeModal();
      await refreshAll(true);
      notifyScheduleResult(res, 'Scheduling');
      return;
    }

    if (form.id === 'rescheduleForm') {
      const id = form.dataset?.id;
      const when = new Date(obj.scheduled_at);
      if (!Number.isFinite(when.getTime()) || when.getTime() < Date.now() + 10000) {
        throw new Error('Schedule must be in the future.');
      }

      if (isDemo()) {
        return mutateDemo(d => {
          d.jobs.find(j => j.id === id).run_at = when.toISOString();
        }, 'Publishing job rescheduled');
      }
      await sendJSON(`/v1/jobs/${encodeURIComponent(id)}/reschedule`, { scheduled_at: when.toISOString() });
      closeModal();
      await refreshAll(true);
      if (state.page === 'calendar') await loadCalendar();
      toast('Publishing job rescheduled.');
      return;
    }

    if (form.id === 'ecoOfferForm') {
      const created = await gatewayFetch('/api/v1/ecosystem/offers', {
        method: 'POST',
        body: JSON.stringify({
          name: obj.name,
          category: obj.category,
          customer_mode: obj.customer_mode,
          kpi_focus: obj.kpi_focus,
        }),
      });
      state.ecosystemOffers = [created, ...(state.ecosystemOffers || [])];
      render();
      toast('Offer created. Link a persona and click Validate.');
      return;
    }
    if (form.id === 'ecoPersonaForm') {
      const created = await gatewayFetch('/api/v1/ecosystem/personas', {
        method: 'POST',
        body: JSON.stringify({
          name: obj.name,
          offer_id: obj.offer_id || null,
          segment_type: obj.segment_type,
          language: obj.language || 'en',
        }),
      });
      state.ecosystemPersonas = [created, ...(state.ecosystemPersonas || [])];
      render();
      toast('Persona added.');
      return;
    }
    if (form.id === 'ecoFieldForm') {
      const created = await gatewayFetch('/api/v1/ecosystem/field-capture', {
        method: 'POST',
        body: JSON.stringify({
          full_name: obj.full_name,
          phone_or_email: obj.phone_or_email,
          attribution_code: obj.attribution_code || null,
          source_channel: obj.source_channel || 'mela',
          consent_granted: Boolean(obj.consent_granted),
        }),
      });
      state.ecosystemFieldLeads = [created, ...(state.ecosystemFieldLeads || [])];
      await refreshAll(true);
      toast('Field lead captured and field_lead.captured event emitted.');
      return;
    }
    if (form.id === 'p2CrmForm') {
      const created = await gatewayFetch('/api/v1/operations-os/crm', {
        method: 'POST',
        body: JSON.stringify({
          full_name: obj.full_name,
          phone_or_email: obj.phone_or_email,
          account_type: obj.account_type || 'b2c',
          lead_score: Number(obj.lead_score || 50),
        }),
      });
      state.phase2Crm = [created, ...(state.phase2Crm || [])];
      await refreshAll(true);
      toast('CRM record created and lead.created event emitted.');
      return;
    }
    if (form.id === 'p2LifecycleForm') {
      const created = await gatewayFetch('/api/v1/operations-os/lifecycle', {
        method: 'POST',
        body: JSON.stringify({
          name: obj.name,
          template_type: obj.template_type,
          capacity_limit: obj.capacity_limit ? Number(obj.capacity_limit) : null,
          current_count: Number(obj.current_count || 0),
        }),
      });
      state.phase2Lifecycle = [created, ...(state.phase2Lifecycle || [])];
      render();
      toast('Lifecycle entity created.');
      return;
    }
    if (form.id === 'ytOutlierForm') {
      const brandId = form.dataset.brandId || null;
      const res = await gatewayFetch('/api/v1/insights/youtube/competitor-outliers', {
        method: 'POST',
        body: JSON.stringify({ handle: obj.handle, brand_id: brandId }),
      });
      state.ytOutliersResult = res;
      await refreshAll(true);
      toast(`Scanned ${res.videos_scanned || 0} videos from ${res.channel?.handle || obj.handle}.`);
      return;
    }
    if (form.id === 'p3ChatbotForm') {
      const res = await gatewayFetch('/api/v1/phase3/chatbot/message', {
        method: 'POST',
        body: JSON.stringify({
          message_text: obj.message_text,
          channel: obj.channel || 'whatsapp',
        }),
      });
      state.phase3Chats = [res, ...(state.phase3Chats || [])];
      await refreshAll(true);
      toast(res.handoff_required ? 'Low confidence / sensitive topic — flagged for human handoff.' : 'Chatbot replied.');
      return;
    }
    if (form.id === 'p2FieldTaskForm') {
      const created = await gatewayFetch('/api/v1/operations-os/field-tasks', {
        method: 'POST',
        body: JSON.stringify({ title: obj.title, assigned_to: obj.assigned_to || 'field-team' }),
      });
      state.phase2Tasks = [created, ...(state.phase2Tasks || [])];
      await refreshAll(true);
      toast('Field task assigned.');
      return;
    }
    if (form.id === 'p2D2cOrderForm') {
      const res = await gatewayFetch('/api/v1/operations-os/orders/d2c', {
        method: 'POST',
        body: JSON.stringify({
          lifecycle_entity_id: obj.lifecycle_entity_id || null,
          quantity: Number(obj.quantity || 1),
          amount_inr: Number(obj.amount_inr || 0),
        }),
      });
      await refreshAll(true);
      toast(res.stock_deducted ? 'D2C order paid & stock deducted.' : 'D2C order recorded.');
      return;
    }
    if (form.id === 'p3AbForm') {
      state.phase3AbResult = await gatewayFetch('/api/v1/phase3/ab-experiments/evaluate', {
        method: 'POST',
        body: JSON.stringify({
          name: 'Quick A/B Check',
          variant_a_views: Number(obj.variant_a_views || 1000),
          variant_a_conversions: Number(obj.variant_a_conversions || 0),
          variant_b_views: Number(obj.variant_b_views || 1000),
          variant_b_conversions: Number(obj.variant_b_conversions || 0),
        }),
      });
      render();
      toast('A/B statistical significance evaluated.');
      return;
    }
    if (form.id === 'requestChangesForm') {
      const id = form.dataset?.id;
      const feedback = String(obj.comment || '').trim() || 'Changes requested by reviewer';
      if (isDemo()) {
        return mutateDemo(d => {
          const item = d.content.find(c => c.id === id);
          if (item) {
            item.status = 'changes_requested';
            item.rejection_reason = feedback;
          }
        }, 'Revisions requested');
      }
      await gatewayFetch(`/api/v1/content/${encodeURIComponent(id)}/request-changes`, {
        method: 'POST',
        body: JSON.stringify({ comment: feedback })
      });
      state.content = state.content.map(item => item.id === id ? { ...item, status: 'changes_requested', rejection_reason: feedback } : item);
      closeModal();
      await refreshAll(true);
      toast('Revisions requested from author.');
      return;
    }

    if (form.id === 'rejectForm') {
      const id = form.dataset?.id;
      const reason = String(obj.reason || '').trim() || 'Needs revision';
      if (isDemo()) {
        return mutateDemo(d => {
          const item = d.content.find(x => x.id === id);
          if (item) {
            item.status = 'rejected';
            item.rejection_reason = reason;
          }
        }, 'Creative rejected');
      }
      assertValidResponse(
        await sendJSON(`/v1/content/${encodeURIComponent(id)}/reject`, { comment: reason }),
        'Rejection failed: empty server response.'
      );
      state.content = state.content.map(item => item.id === id ? { ...item, status: 'rejected', rejection_reason: reason } : item);
      closeModal();
      await refreshAll(true);
      toast('Creative returned to rejected state.');
      return;
    }

    if (form.id === 'suggestTopicsForm') {
      const campaignId = form.dataset?.id;
      const topic = String(obj.topic || '').trim();
      if (topic.length < 3) throw new Error('Enter at least 3 characters for the topic angle.');
      const planForm = $('weeklyPlanForm');
      const brand = planForm?.querySelector('[name="brand"]')?.value || 'yuj-foundation';
      const platform = planForm?.querySelector('[name="platform"]')?.value || 'instagram';
      let topics;
      if (isDemo()) {
        topics = [
          `Introduction to ${topic}`,
          `Practical daily questions about ${topic}`,
          `How families can explore ${topic} together`,
          `Real stories and lessons around ${topic}`,
          `Everyday exercises for ${topic}`
        ];
      } else {
        const res = await sendJSON('/v1/planning/objective-preview', {
          campaign_id: campaignId,
          brand,
          platform,
          seed_topic: topic,
          count: 5
        });
        topics = res.suggested_topics;
      }
      state.plannerTopics = topics.join('\n');
      if (planForm) {
        const ta = planForm.querySelector('#planTopics');
        if (ta) ta.value = state.plannerTopics;
      }
      closeModal();
      toast('Suggested angles added. Edit them before saving plan.');
      return;
    }

    if (form.id === 'uploadForm') {
      const f = fd.get('file');
      if (typeof File !== 'undefined' && f instanceof File) {
        if (!f.size) throw new Error('Select an image file');
        if (!/^image\/(png|jpeg|webp)$/.test(f.type)) throw new Error('Only PNG, JPEG and WEBP accepted');
        if (f.size > 8 * 1024 * 1024) throw new Error('Image exceeds 8MB size limit');
      }
      if (isDemo()) {
        return mutateDemo(d => {
          d.content.unshift({
            id: rid('draft'),
            brand: obj.brand,
            campaign_id: obj.campaign_id || null,
            caption: String(obj.caption).trim(),
            status: 'draft',
            content_type: 'image',
            media_id: rid('demo-upload'),
            created_at: new Date().toISOString()
          });
        }, 'Manual draft asset saved to queue');
      }
      const upload = new FormData();
      upload.append('brand', obj.brand);
      upload.append('file', f);
      const media = await gatewayFetch('/api/social/v1/assets', { method: 'POST', body: upload });
      const draft = {
        brand: obj.brand,
        caption: String(obj.caption).trim(),
        media_id: media.id,
        content_type: 'image',
        campaign_id: obj.campaign_id || null,
        language: 'en'
      };
      await sendJSON('/v1/content', draft);
      closeModal();
      await refreshAll(true);
      toast('Image uploaded as an unapproved draft.');
      return;
    }

    if (form.id === 'createWorkspaceForm') {
      const payload = { name: String(obj.name || '').trim(), kind: obj.kind || 'standard', client_name: String(obj.client_name || '').trim() || null };
      if (isDemo()) {
        const wid = rid('wks');
        mutateDemo(d => {
          d.workspaces = d.workspaces || [];
          d.workspaces.push({ id: wid, name: payload.name, slug: wid, kind: payload.kind, client_name: payload.client_name, plan_tier: payload.kind === 'client' ? 'AGENCY' : 'STARTER', subscription_status: 'active', your_role: 'OWNER', brand_access_mode: 'all' });
        }, 'Workspace created');
        return;
      }
      const created = await gatewayFetch('/api/v1/workspaces', { method: 'POST', body: JSON.stringify(payload) });
      if (created?.id) {
        state.workspaceId = created.id;
        if (typeof window !== 'undefined' && window.__yujSetWorkspaceId) window.__yujSetWorkspaceId(state.workspaceId);
      }
      await refreshAll(true);
      toast('Isolated workspace created.');
      return;
    }

    if (form.id === 'inviteMemberForm') {
      const allowedBrandIds = fd.getAll('allowed_brand_ids');
      const payload = { email: String(obj.email || '').trim(), role: obj.role || 'EDITOR', allowed_brand_ids: allowedBrandIds };
      if (isDemo()) {
        return mutateDemo(d => {
          d.membersData = d.membersData || { members: [], invitations: [] };
          d.membersData.invitations.unshift({ id: rid('inv'), email: payload.email, role: payload.role, status: 'pending', expires_at: dt(7) });
        }, 'Team invitation recorded');
      }
      state.lastCreatedInvite = await gatewayFetch('/api/v1/workspaces/invitations', { method: 'POST', body: JSON.stringify(payload) });
      await refreshAll(true);
      toast('Workspace invitation generated.');
      return;
    }

    if (form.id === 'acceptInviteForm') {
      const token = String(obj.invite_token || '').trim();
      if (isDemo()) {
        toast('Demo mode simulates accepted invitations.');
        return;
      }
      const res = await gatewayFetch('/api/v1/workspaces/invitations/accept', { method: 'POST', body: JSON.stringify({ invite_token: token }) });
      if (res?.workspace_id) {
        state.workspaceId = res.workspace_id;
        if (typeof window !== 'undefined' && window.__yujSetWorkspaceId) window.__yujSetWorkspaceId(state.workspaceId);
      }
      await refreshAll(true);
      toast('Joined workspace cleanly.');
      return;
    }

    if (form.id === 'memberPermsForm') {
      const uid = form.dataset?.userId;
      const mode = obj.brand_access_mode || 'all';
      const brandPerms = (state.brands || []).map(b => ({
        brand_id: b.id,
        can_view: !!fd.get(`bp_${b.id}_view`),
        can_edit: !!fd.get(`bp_${b.id}_edit`),
        can_approve: !!fd.get(`bp_${b.id}_approve`),
        can_publish: !!fd.get(`bp_${b.id}_publish`)
      })).filter(bp => bp.can_view || bp.can_edit || bp.can_approve || bp.can_publish);
      if (isDemo()) {
        return mutateDemo(d => {
          const m = (d.membersData?.members || []).find(x => x.user_id === uid);
          if (m) {
            m.role = obj.role;
            m.brand_access_mode = mode;
            m.brand_permissions = brandPerms;
          }
        }, 'Member permissions updated');
      }
      await gatewayFetch(`/api/v1/workspaces/members/${encodeURIComponent(uid)}`, {
        method: 'PATCH',
        body: JSON.stringify({ role: obj.role, brand_access_mode: mode, brand_permissions: brandPerms })
      });
      closeModal();
      await refreshAll(true);
      toast('Updated member role & per-brand ACLs.');
      return;
    }

    if (form.id === 'createReviewLinkForm') {
      const cids = fd.getAll('content_ids');
      const payload = {
        title: String(obj.title || 'Client Review').trim(),
        brand_id: obj.brand_id || null,
        content_ids: cids,
        allow_decision: !!fd.get('allow_decision'),
        expires_hours: Number(obj.expires_hours || 168)
      };
      if (isDemo()) {
        return mutateDemo(d => {
          d.reviewLinks = d.reviewLinks || [];
          d.reviewLinks.unshift({ id: rid('rev'), ...payload, revoked: false, expires_at: dt(7) });
        }, 'Client review link created');
      }
      state.lastCreatedReviewLink = await gatewayFetch('/api/v1/agency/review-links', { method: 'POST', body: JSON.stringify(payload) });
      await refreshAll(true);
      toast('Tokenized client review link generated.');
      return;
    }

    if (form.id === 'notifPrefsForm') {
      const events = {};
      SAAS_NOTIFICATION_EVENTS.forEach(([evKey]) => {
        const enabled = !!fd.get(`ev_${evKey}`);
        events[evKey] = { in_app: enabled, email: enabled };
      });
      const payload = {
        in_app_enabled: !!fd.get('in_app_enabled'),
        email_enabled: !!fd.get('email_enabled'),
        email_address: String(obj.email_address || '').trim() || null,
        events
      };
      if (isDemo()) {
        return mutateDemo(d => { d.notificationPrefs = { ...(d.notificationPrefs || {}), ...payload }; }, 'Notification preferences saved');
      }
      state.notificationPrefs = await gatewayFetch('/api/v1/notifications/preferences', { method: 'PUT', body: JSON.stringify(payload) });
      closeModal();
      toast('Notification preferences updated.');
      return;
    }

    if (form.id === 'privacySettingsForm') {
      const payload = {
        retention_days: Math.max(30, Number(obj.retention_days || 365)),
        allow_client_review_links: !!fd.get('allow_client_review_links'),
        redact_emails_in_exports: !!fd.get('redact_emails_in_exports')
      };
      if (isDemo()) {
        state.privacySettings = payload;
        render();
        toast('Privacy controls saved (preview mode)');
        return;
      }
      state.privacySettings = await gatewayFetch('/api/v1/privacy/settings', { method: 'PUT', body: JSON.stringify(payload) });
      toast('Privacy policy saved.');
      return;
    }

    if (form.id === 'deleteAccountForm') {
      if (isDemo()) {
        toast('Preview mode has no permanent account to delete.', 'error');
        return;
      }
      await gatewayFetch('/api/v1/account', {
        method: 'DELETE',
        body: JSON.stringify({ confirm_phrase: String(obj.confirm_phrase || ''), password: String(obj.password || '') })
      });
      closeModal();
      toast('Account deleted permanently.');
      return logout();
    }
  } catch (ex) {
    notifyActionError(ex);
  } finally {
    state.busy = false;
    prevButtonStates.forEach(([b, wasDisabled]) => { b.disabled = wasDisabled; });
  }
}

async function logout() {
  if (env.mode === 'demo') {
    toast('Preview mode operates offline without a gateway session.');
    return;
  }
  try {
    await gatewayFetch('/api/logout', { method: 'POST' });
  } catch {}
  state.csrf = '';
  state.workspaceId = '';
  state.role = 'VIEWER';
  state.brands = [];
  state.workspaces = [];
  if (typeof window !== 'undefined' && window.__yujSyncAuth) {
    window.__yujSyncAuth('', env.mode, false, '');
  }
  await refreshAll();
}

// --------------------------------------------------------------------------
// 21. EVENT LISTENERS & LIFECYCLE WIRING
// --------------------------------------------------------------------------
if (typeof document !== 'undefined') {
  document.addEventListener('click', ev => {
    const nav = ev.target.closest('button[data-page]');
    if (nav) {
      navigate(nav.dataset.page);
      return;
    }
    const button = ev.target.closest('[data-action]');
    if (button) {
      ev.preventDefault();
      handleAction(button);
    }
  });

  document.addEventListener('submit', ev => {
    if (ev.target.id === 'loginForm') return;
    ev.preventDefault();
    handleForm(ev.target);
  });

  document.addEventListener('change', ev => {
    if (ev.target.classList?.contains('account-brand-select')) {
      const accountId = ev.target.dataset?.accountId;
      const brandId = ev.target.value;
      if (!accountId || !brandId || isDemo()) return;
      gatewayFetch(`/api/v1/accounts/${encodeURIComponent(accountId)}/assign-brand`, {
        method: 'POST',
        body: JSON.stringify({ brand_id: brandId })
      }).then(() => {
        toast('Updated account brand mapping.');
        return refreshAll(true);
      }).catch(err => toast(err.message || 'Could not assign brand', 'error'));
      return;
    }
    if (ev.target.id === 'intelHubBrandSelect') {
      state.intelBrand = ev.target.value;
      if (!isDemo() && state.intelBrand) {
        gatewayFetch(`/api/v1/intelligence/dashboard?brand_id=${encodeURIComponent(state.intelBrand)}`)
          .then(d => { state.intelDashboard = d; state.intelRecommendations = d.recommendations || []; render(); })
          .catch(err => toast(err.message, 'error'));
      } else {
        render();
      }
    }
    if (ev.target.id === 'reviewCategoryFilter') {
      state.reviewCategoryFilter = ev.target.value;
      render();
    }
    if (ev.target.id === 'campaignBrandFilter' || ev.target.id === 'reviewBrandFilter' || ev.target.id === 'calendarBrandFilter') {
      state.brandFilter = ev.target.value;
      render();
      if (state.page === 'calendar' && !isDemo()) loadCalendar();
    }
    if (ev.target.id === 'calendarPlatformFilter') {
      state.calendarPlatformFilter = ev.target.value;
      render();
    }
    if (ev.target.id === 'calendarStatusFilter') {
      state.calendarStatusFilter = ev.target.value;
      render();
    }
    if (ev.target.id === 'campaignStatusFilter') {
      state.campaignStatusFilter = ev.target.value;
      render();
    }
    if (ev.target.id === 'planCampaignSelect') {
      state.selectedCampaign = ev.target.value;
      state.plannerBrand = '';
      state.plannerTopics = '';
      render();
    }
    if (ev.target.id === 'planBrandSelect') {
      state.plannerBrand = ev.target.value;
      state.plannerPlatform = 'instagram';
      const topicsEl = $('planTopics');
      if (topicsEl) state.plannerTopics = topicsEl.value;
      render();
    }
    if (ev.target.id === 'planPlatformSelect') {
      state.plannerPlatform = ev.target.value;
      const topicsEl = $('planTopics');
      if (topicsEl) state.plannerTopics = topicsEl.value;
    }
    if (ev.target.id === 'planStartDate') {
      state.plannerWeek = ev.target.value;
    }
    if (ev.target.id === 'learningBrandSelect') {
      state.learningBrand = ev.target.value;
      if (isDemo()) {
        state.learning = computeDemoLearning(state.learningBrand === 'all' ? null : state.learningBrand);
        render();
      } else {
        const qs = state.learningBrand === 'all' ? '' : `?brand_id=${encodeURIComponent(state.learningBrand)}`;
        gatewayFetch('/api/v1/intelligence/learning' + qs).then(data => {
          state.learning = data;
          render();
        }).catch(err => toast(err.message, 'error'));
      }
    }
  });

  document.addEventListener('input', ev => {
    if (ev.target.id === 'analyticsSearchInput') {
      state.analyticsSearchQuery = ev.target.value;
      render();
      const inp = $('analyticsSearchInput');
      if (inp) {
        inp.focus();
        inp.setSelectionRange(inp.value.length, inp.value.length);
      }
    }
    if (ev.target.id === 'planTopics') {
      state.plannerTopics = ev.target.value;
    }
    if (ev.target.id === 'commandPaletteInput') {
      renderPaletteResults(ev.target.value);
    }
  });

  $('modalCloseBtn')?.addEventListener('click', closeModal);
  $('mobileNavBtn')?.addEventListener('click', () => {
    $('sidebar')?.classList.toggle('open');
  });
  $('sidebarCollapseBtn')?.addEventListener('click', () => {
    const shell = $('appShell');
    if (shell) {
      shell.classList.toggle('sidebar-collapsed');
      try {
        localStorage.setItem('yuj_sidebar_collapsed', shell.classList.contains('sidebar-collapsed'));
      } catch {}
      setTimeout(() => syncActiveSidebarPill(false), 260);
    }
  });
  if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
    window.addEventListener('resize', () => syncActiveSidebarPill(true));
  }
  $('themeToggleBtn')?.addEventListener('click', toggleTheme);
  $('notificationsBtn')?.addEventListener('click', notificationsModal);
  $('commandPaletteTrigger')?.addEventListener('click', openCommandPalette);

  document.addEventListener('dragstart', ev => {
    const chip = ev.target?.closest?.('[data-job-id]');
    if (chip && ev.dataTransfer) {
      ev.dataTransfer.setData('text/plain', chip.dataset.jobId);
      ev.dataTransfer.effectAllowed = 'move';
    }
  });
  document.addEventListener('dragover', ev => {
    if (ev.target?.closest?.('[data-drop-date]')) {
      ev.preventDefault();
    }
  });
  document.addEventListener('drop', async ev => {
    const cell = ev.target?.closest?.('[data-drop-date]');
    if (!cell || !ev.dataTransfer) return;
    ev.preventDefault();
    const jobId = ev.dataTransfer.getData('text/plain');
    const targetIso = cell.dataset?.dropDate;
    if (!jobId || !targetIso) return;
    const job = [...(state.calendarEntries || []), ...state.jobs].find(x => x.id === jobId);
    if (!job || !['scheduled', 'held'].includes(job.status)) {
      return toast('Only scheduled jobs can be drag-rescheduled', 'error');
    }
    const prev = new Date(job.run_at || Date.now());
    const nextDate = new Date(targetIso);
    nextDate.setHours(Number.isFinite(prev.getHours()) ? prev.getHours() : 18, Number.isFinite(prev.getMinutes()) ? prev.getMinutes() : 0, 0, 0);
    if (nextDate.getTime() < Date.now() + 10000) {
      return toast('Drop target time must be in the future', 'error');
    }
    try {
      if (isDemo()) {
        mutateDemo(d => {
          const item = d.jobs.find(x => x.id === jobId);
          if (item) item.run_at = nextDate.toISOString();
        }, 'Job rescheduled via drag & drop');
      } else {
        await sendJSON(`/v1/jobs/${encodeURIComponent(jobId)}/reschedule`, { scheduled_at: nextDate.toISOString() });
        await refreshAll(true);
        await loadCalendar();
        toast('Publish job rescheduled.');
      }
    } catch (err) {
      toast(err.message, 'error');
    }
  });

  // Non-native role="button" elements (KPI cards, chart points) must respond to Enter and Space.
  document.addEventListener('keydown', ev => {
    const el = ev.target;
    if (!el || el.tagName === 'BUTTON' || el.tagName === 'A' || el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT') return;
    const pt = el.closest?.('.pulse-point-group');
    if (pt && (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft')) {
      const all = Array.from(pt.parentElement.querySelectorAll('.pulse-point-group'));
      const next = all[all.indexOf(pt) + (ev.key === 'ArrowRight' ? 1 : -1)];
      if (next) { ev.preventDefault(); next.focus(); }
      return;
    }
    if ((ev.key === 'Enter' || ev.key === ' ') && el.getAttribute?.('role') === 'button' && el.dataset?.action) {
      ev.preventDefault();
      el.click();
    }
  });
  document.addEventListener('focusin', ev => {
    const g = ev.target?.closest?.('.pulse-point-group');
    if (g) ccShowPulsePoint(g);
  });

  document.addEventListener('keydown', ev => {
    const tab = ev.target?.closest?.('[role="tab"]');
    if (tab && (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft')) {
      const list = tab.closest('[role="tablist"]');
      const tabs = list ? Array.from(list.querySelectorAll('[role="tab"]')) : [];
      const idx = tabs.indexOf(tab);
      if (idx !== -1 && tabs.length) {
        ev.preventDefault();
        const next = tabs[(idx + (ev.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length];
        next.focus();
        next.click();
        return;
      }
    }
    if (ev.key === 'Escape') {
      if ($('commandPaletteOverlay')?.classList.contains('open')) {
        closeCommandPalette();
      } else if ($('modalOverlay')?.classList.contains('open')) {
        closeModal();
      } else {
        $('sidebar')?.classList.remove('open');
      }
    }
    if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === 'k') {
      ev.preventDefault();
      openCommandPalette();
    }
  });

  // 3D KPI Card Hover Tilt Microinteraction (Max 3.5 deg, disabled on touch/reduced-motion)
  document.addEventListener('mousemove', ev => {
    // Interactive point hover tracking
    const pulsePoint = ev.target.closest('[data-action="pulse-hover-point"]');
    if (pulsePoint && !pulsePoint.classList.contains('is-active')) ccShowPulsePoint(pulsePoint);

    const perfPoint = ev.target.closest('[data-action="perf-hover-point"]');
    if (perfPoint) {
      const date = perfPoint.dataset.date;
      const eng = perfPoint.dataset.eng;
      const views = perfPoint.dataset.views;
      const x = parseFloat(perfPoint.dataset.x);
      const y = parseFloat(perfPoint.dataset.y);
      const tooltip = $('perfTrendTooltip');
      if (tooltip) {
        tooltip.style.left = `${Math.max(14, Math.min(86, (x / 540) * 100))}%`;
        tooltip.style.top = `${Math.max(6, y - 38)}px`;
        tooltip.innerHTML = `
          <div style="color:#6C7A8D; font-weight:700; margin-bottom:2px;">${e(date)}</div>
          <div style="color:#FF793D; font-weight:700;">● Eng: ${formatNumber(Number(eng))}</div>
          <div style="color:#16B8E8; font-weight:700;">● Views: ${formatNumber(Number(views))}</div>
        `;
      }
    }
  });

  $('logoutBtn')?.addEventListener('click', logout);
  if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
    window.addEventListener('yuj:refresh', () => refreshAll(true));
    window.addEventListener('yuj:toast', ev => {
      if (ev?.detail?.message) toast(ev.detail.message, ev.detail.type === 'error' ? 'error' : 'success');
    });
  }

  boot();
}

// --------------------------------------------------------------------------
// 22. EXPORT COMPATIBILITY HARNESS (TEST SUITES & HEADLESS VERIFICATION)
// --------------------------------------------------------------------------
if (typeof globalThis !== 'undefined') {
  globalThis.__probe = {
    state,
    render,
    renderOverview,
    renderCampaigns,
    renderPlanner,
    renderCreative,
    renderReviews,
    renderCalendar,
    renderAnalytics,
    renderEcosystem,
    renderOperations,
    renderSettings
  };
  globalThis.testAPI = {
    state,
    handleForm,
    handleAction,
    render,
    refreshAll,
    resolveMedia,
    loadDemo
  };
}

// Expose Engine 15 asset uploader globally for engine15.html integration
if (typeof window !== 'undefined') {
  window.uploadEngine15Asset = async function(blobOrBase64, metadata = {}) {
    try {
      let fileBlob;
      if (typeof blobOrBase64 === 'string' && blobOrBase64.startsWith('data:')) {
        const arr = blobOrBase64.split(',');
        const mime = arr[0].match(/:(.*?);/)[1];
        const bstr = atob(arr[1]);
        let n = bstr.length;
        const u8arr = new Uint8Array(n);
        while (n--) {
          u8arr[n] = bstr.charCodeAt(n);
        }
        fileBlob = new Blob([u8arr], { type: mime });
      } else {
        fileBlob = blobOrBase64;
      }

      const formData = new FormData();
      formData.append('file', fileBlob, metadata.filename || 'engine15_render.png');
      formData.append('metadata', JSON.stringify({
        archetype: metadata.archetype || 'auto',
        compositionScore: metadata.compositionScore || null,
        generatedAt: new Date().toISOString()
      }));

      return await gatewayFetch('/api/social/v1/assets', {
        method: 'POST',
        body: formData
      });
    } catch (err) {
      console.error('Failed to upload Engine 15 asset:', err);
      throw err;
    }
  };
}
