import { ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";
import "./KpiCard.css";

export default function KpiCard({
  title,
  value,
  unit,
  description,
  icon: Icon,
  tone = "teal",
  to,
}) {
  return (
    <article className={`metric-card metric-${tone}`}>

      <div className="metric-card-top">

        <span className="metric-label">
          {title}
        </span>

        {Icon && (
          <div className="metric-icon">
            <Icon size={21} strokeWidth={1.8} />
          </div>
        )}

      </div>

      <div className="metric-value-row">

        <span className="metric-value">
          {value ?? "—"}
        </span>

        {unit && (
          <span className="metric-unit">
            {unit}
          </span>
        )}

      </div>

      <div className="metric-card-bottom">

        <p className="metric-description">
          {description}
        </p>

        {to && (
          <Link
            to={to}
            className="metric-detail-link"
            aria-label={`View ${title} details`}
          >
            <ChevronRight size={17} />
          </Link>
        )}

      </div>

    </article>
  );
}