import React from 'react';
import { Bell, Share2 } from 'lucide-react';
import './TopHeader.css';

const TopHeader = () => {
  return (
    <header className="top-header">
      <div className="header-left">
        <h1>Aetherius</h1>
        <div className="divider"></div>
        <div className="automation-pill">
          Automation Rule: Sync to Sheets
        </div>
      </div>
      
      <div className="header-right">
        <button className="icon-btn">
          <Bell size={20} />
        </button>
        <button className="icon-btn">
          <Share2 size={20} />
        </button>
        <div className="user-avatar"></div>
      </div>
    </header>
  );
};

export default TopHeader;
