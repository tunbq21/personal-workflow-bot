import React from 'react';
import { Calendar, Clock } from 'lucide-react';
import './ActionCard.css';

const ActionCard = () => {
  return (
    <div className="action-card">
      <div className="card-message">
        Đã hiểu! Đang đồng bộ với Google Sheets...
      </div>
      
      <div className="card-details">
        <div className="detail-item">
          <Calendar size={16} className="detail-icon" />
          <div className="detail-content">
            <span className="detail-label">Event</span>
            <span className="detail-value">Afternoon Meeting</span>
          </div>
        </div>
        
        <div className="detail-divider"></div>
        
        <div className="detail-item">
          <Clock size={16} className="detail-icon" />
          <div className="detail-content">
            <span className="detail-label">Time</span>
            <span className="detail-value">15:00 Today</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ActionCard;
