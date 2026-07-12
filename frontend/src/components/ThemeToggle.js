import React, { useState } from 'react';
import { Sun, Moon } from 'lucide-react';
import { Button } from './ui/button';
import { getInitialTheme, applyTheme } from '../lib/theme';

const ThemeToggle = () => {
  const [theme, setTheme] = useState(getInitialTheme);

  const toggle = () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    applyTheme(next);
    setTheme(next);
  };

  return (
    <Button
      variant="ghost"
      size="icon"
      onClick={toggle}
      aria-label={theme === 'dark' ? 'Mudar para tema claro' : 'Mudar para tema escuro'}
      data-testid="theme-toggle"
    >
      {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
    </Button>
  );
};

export default ThemeToggle;
