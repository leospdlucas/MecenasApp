import React from 'react';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '../ui/collapsible';
import { ChevronDown, ChevronUp } from 'lucide-react';

export const FacetSection = ({ title, isOpen, onToggle, children }) => (
  <Collapsible open={isOpen} onOpenChange={onToggle}>
    <CollapsibleTrigger className="flex items-center justify-between w-full py-2 text-sm font-semibold hover:text-verde-600 dark:hover:text-verde-300">
      {title}
      {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
    </CollapsibleTrigger>
    <CollapsibleContent className="pt-2 pb-4">{children}</CollapsibleContent>
  </Collapsible>
);
