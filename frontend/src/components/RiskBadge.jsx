import React from 'react';

export default function RiskBadge({ score, category, details }) {
  const numericScore = typeof score === 'number' ? score : (score?.score || 0);
  
  let badgeClass = 'risk-low';
  let label = category || 'Low Risk';

  if (numericScore >= 70) {
    badgeClass = 'risk-critical';
    label = category || 'Critical / Abandoned';
  } else if (numericScore >= 40) {
    badgeClass = 'risk-high';
    label = category || 'At Risk / Inactive';
  } else if (numericScore >= 20) {
    badgeClass = 'risk-medium';
    label = category || 'Moderate Risk';
  }

  return (
    <div className={`risk-badge-wrapper ${badgeClass}`} title={details?.evidence?.join('\n') || ''}>
      <span className="risk-score-value">{numericScore}</span>
      <span className="risk-score-slash">/100</span>
      <span className="risk-category-label">{label}</span>
    </div>
  );
}
