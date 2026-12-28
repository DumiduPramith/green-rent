import { HTTP_INTERCEPTORS, HttpClient } from '@angular/common/http';
import {
  HttpClientTestingModule,
  HttpTestingController,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { AuthInterceptor } from './auth.interceptor';

describe('AuthInterceptor', () => {
  const api = 'http://localhost:5000/api/';
  let http: HttpClient;
  let backend: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule],
      providers: [
        { provide: HTTP_INTERCEPTORS, useClass: AuthInterceptor, multi: true },
      ],
    });
    http = TestBed.inject(HttpClient);
    backend = TestBed.inject(HttpTestingController);
    localStorage.setItem('token', 'abc');
  });

  afterEach(() => {
    backend.verify();
    localStorage.clear();
  });

  it('sends the token to the api only', () => {
    http.get(api + 'x').subscribe();
    http.get('https://example.com/x').subscribe();
    expect(
      backend.expectOne(api + 'x').request.headers.get('Authorization')
    ).toBe('Bearer abc');
    expect(
      backend
        .expectOne('https://example.com/x')
        .request.headers.has('Authorization')
    ).toBeFalse();
  });

  it('logs out on 401, except for a failed login', () => {
    const fail = (path: string) => {
      http.post(api + path, {}).subscribe({ error: () => {} });
      backend
        .expectOne(api + path)
        .flush(null, { status: 401, statusText: 'Unauthorized' });
    };
    fail('login');
    expect(localStorage.getItem('token')).toBe('abc');
    fail('book');
    expect(localStorage.getItem('token')).toBeNull();
  });
});
