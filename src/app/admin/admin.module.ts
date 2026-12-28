import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule, Routes } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { MatDialogModule } from '@angular/material/dialog';
import { MatSnackBarModule } from '@angular/material/snack-bar';
import { CoreModule } from '../user/core/core.module';
import { SharedModule } from '../user/shared/shared.module';
import { AdminComponent } from './admin.component';
import { adminGuard } from './admin.guard';

const routes: Routes = [
  { path: '', component: AdminComponent, canActivate: [adminGuard] },
];

@NgModule({
  declarations: [AdminComponent],
  imports: [
    CommonModule,
    RouterModule.forChild(routes),
    MatButtonModule,
    MatDialogModule,
    MatSnackBarModule,
    CoreModule,
    SharedModule,
  ],
})
export class AdminModule {}
