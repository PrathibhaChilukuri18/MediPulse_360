import {
  LayoutDashboard,
  Activity,
  Building2,
  BedDouble,
  UsersRound,
  BrainCircuit,
  BellRing,
  Database,
} from "lucide-react";

export const ROLES = {
  ADMIN: "Hospital Administrator",
  DOCTOR: "Doctor",
  OPERATIONS: "Operations Manager",
  PHARMACY: "Pharmacy Manager",
  LABORATORY: "Laboratory Manager",
  ANALYST: "Data Analyst",
};

export const navigationItems = [
  {
    label: "Executive Overview",
    path: "/dashboard",
    icon: LayoutDashboard,
    roles: [
      ROLES.ADMIN,
      ROLES.OPERATIONS,
      ROLES.ANALYST,
    ],
  },
  {
    label: "Live Patient Flow",
    path: "/live-flow",
    icon: Activity,
    roles: [
      ROLES.ADMIN,
      ROLES.OPERATIONS,
    ],
  },
  {
    label: "Department Performance",
    path: "/departments",
    icon: Building2,
    roles: [
      ROLES.ADMIN,
      ROLES.DOCTOR,
      ROLES.OPERATIONS,
      ROLES.LABORATORY,
      ROLES.ANALYST,
    ],
  },
  {
    label: "Bed & Ward Monitor",
    path: "/beds",
    icon: BedDouble,
    roles: [
      ROLES.ADMIN,
      ROLES.OPERATIONS,
    ],
  },
  {
    label: "Patient 360",
    path: "/patients",
    icon: UsersRound,
    roles: [
      ROLES.ADMIN,
      ROLES.DOCTOR,
    ],
  },
  {
    label: "Predictive Analytics",
    path: "/forecasts",
    icon: BrainCircuit,
    roles: [
      ROLES.ADMIN,
      ROLES.OPERATIONS,
      ROLES.ANALYST,
    ],
  },
  {
    label: "Alert Management",
    path: "/alerts",
    icon: BellRing,
    roles: [
      ROLES.ADMIN,
      ROLES.OPERATIONS,
      ROLES.PHARMACY,
      ROLES.LABORATORY,
    ],
  },
  {
    label: "Data Quality",
    path: "/data-quality",
    icon: Database,
    roles: [
      ROLES.ADMIN,
      ROLES.ANALYST,
    ],
  },
];

export function getNavigation(role) {
  return navigationItems.filter(
    (item) => item.roles.includes(role)
  );
}

export function getDefaultRoute(role) {
  switch (role) {
    case ROLES.ADMIN:
    case ROLES.OPERATIONS:
    case ROLES.ANALYST:
      return "/dashboard";

    case ROLES.DOCTOR:
      return "/patients";

    case ROLES.PHARMACY:
      return "/alerts";

    case ROLES.LABORATORY:
      return "/departments";

    default:
      return "/unauthorized";
  }
}

export function canAccessRoute(role, path) {
  return navigationItems.some(
    (item) =>
      item.path === path &&
      item.roles.includes(role)
  );
}