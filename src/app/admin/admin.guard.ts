import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

// only hides the page, the backend checks every admin request itself
export const adminGuard: CanActivateFn = () =>
  !!localStorage.getItem('isAdmin') || inject(Router).createUrlTree(['/']);
