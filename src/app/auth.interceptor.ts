import {
  HttpErrorResponse,
  HttpEvent,
  HttpHandler,
  HttpInterceptor,
  HttpRequest,
} from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { LoginChangerService } from './user/core/services/login-changer.service';

@Injectable()
export class AuthInterceptor implements HttpInterceptor {
  constructor(private loginChanger: LoginChangerService) {}

  intercept(
    req: HttpRequest<unknown>,
    next: HttpHandler
  ): Observable<HttpEvent<unknown>> {
    if (!req.url.startsWith('http://localhost:5000/api/')) {
      return next.handle(req);
    }
    const token = localStorage.getItem('token');
    if (token) {
      req = req.clone({ setHeaders: { Authorization: `Bearer ${token}` } });
    }
    return next.handle(req).pipe(
      tap({
        error: (err: HttpErrorResponse) => {
          // the login expired: show the login button again
          if (err.status === 401 && !req.url.endsWith('/api/login')) {
            localStorage.clear();
            this.loginChanger.sendEvent();
          }
        },
      })
    );
  }
}
