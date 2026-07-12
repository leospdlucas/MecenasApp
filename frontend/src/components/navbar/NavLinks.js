import React from 'react';
import { Link } from 'react-router-dom';
import { Search, Video, Building2, Sparkles, Trophy } from 'lucide-react';

export const NavLinks = () => (
  <div className="hidden md:flex items-center space-x-4" data-testid="navbar-links">
    <Link to="/explore" className="text-gray-600 dark:text-gray-300 hover:text-verde-600 dark:hover:text-verde-300 flex items-center space-x-1">
      <Search className="w-4 h-4" />
      <span>Explorar</span>
    </Link>
    <Link to="/lives" className="text-gray-600 dark:text-gray-300 hover:text-verde-600 dark:hover:text-verde-300 flex items-center space-x-1">
      <Video className="w-4 h-4" />
      <span>Lives</span>
    </Link>
    <Link to="/galleries" className="text-gray-600 dark:text-gray-300 hover:text-verde-600 dark:hover:text-verde-300 flex items-center space-x-1">
      <Building2 className="w-4 h-4" />
      <span>Galerias</span>
    </Link>
    <Link to="/matching" className="text-gray-600 dark:text-gray-300 hover:text-verde-600 dark:hover:text-verde-300 flex items-center space-x-1">
      <Sparkles className="w-4 h-4" />
      <span>Matching</span>
    </Link>
    <Link to="/achievements" className="text-gray-600 dark:text-gray-300 hover:text-verde-600 dark:hover:text-verde-300 flex items-center space-x-1">
      <Trophy className="w-4 h-4" />
      <span>Conquistas</span>
    </Link>
  </div>
);
