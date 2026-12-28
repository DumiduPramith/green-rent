import { Component } from '@angular/core';
import { MatDialog } from '@angular/material/dialog';
import { MatSnackBar } from '@angular/material/snack-bar';
import { Observable } from 'rxjs';
import { DeleteConfirmationDialogComponent } from '../user/shared/ad-card/ad-card.component';
import {
  AdminAdInterface,
  AdminService,
  AdminUserInterface,
} from './admin.service';

@Component({
  selector: 'app-admin',
  templateUrl: './admin.component.html',
})
export class AdminComponent {
  ads: AdminAdInterface[] = [];
  users: AdminUserInterface[] = [];
  ownId = Number(localStorage.getItem('userId'));

  constructor(
    private adminService: AdminService,
    private dialog: MatDialog,
    private snackBar: MatSnackBar
  ) {}

  ngOnInit() {
    this.refresh();
  }

  refresh() {
    this.adminService.fetchAds().subscribe({
      next: (ads) => (this.ads = ads),
      error: (err) => this.showError(err),
    });
    this.adminService.fetchUsers().subscribe({
      next: (users) => (this.users = users),
      error: (err) => this.showError(err),
    });
  }

  toggleAd(ad: AdminAdInterface) {
    this.run(this.adminService.setAdStatus(ad.adId, ad.status === 1 ? 0 : 1));
  }

  deleteAd(ad: AdminAdInterface) {
    this.dialog
      .open(DeleteConfirmationDialogComponent)
      .afterClosed()
      .subscribe((result) => {
        if (result?.event === 'confirm') {
          this.run(this.adminService.deleteAd(ad.adId));
        }
      });
  }

  toggleUser(user: AdminUserInterface) {
    this.run(this.adminService.setUserStatus(user.userId, !user.isActive));
  }

  private run(request: Observable<unknown>) {
    request.subscribe({
      next: () => this.refresh(),
      error: (err) => this.showError(err),
    });
  }

  private showError(err: any) {
    this.snackBar.open(err.error?.message ?? 'Something went wrong', 'Close', {
      duration: 5000,
      panelClass: ['snackbar'],
    });
  }
}
