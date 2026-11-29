
package com.zerotrust.attendance.navigation

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.google.firebase.auth.FirebaseAuth
import com.zerotrust.attendance.LoginScreen
import com.zerotrust.attendance.ui.screens.AdminDashboard
import com.zerotrust.attendance.ui.screens.RoleSelectionScreen
import com.zerotrust.attendance.ui.screens.StudentDashboard
import com.zerotrust.attendance.ui.screens.TeacherDashboard

private const val TESTING_EMAIL = "test@gmail.com"

@Composable
fun AppNavigation(
    modifier: Modifier = Modifier
) {
    val navController = rememberNavController()

    NavHost(
        navController = navController,
        startDestination = "login",
        modifier = modifier
    ) {

        // Login
        composable("login") {
            LoginScreen(
                onSignIn = {
                    val email = FirebaseAuth.getInstance()
                        .currentUser?.email

                    val destination =
                        if (email.equals(TESTING_EMAIL, ignoreCase = true)) {
                            "role_selection"
                        } else {
                            "awaiting_role"
                        }

                    navController.navigate(destination) {
                        popUpTo("login") {
                            inclusive = true
                        }
                    }
                }
            )
        }

        // Original role-selection UI for testing account
        composable("role_selection") {
            RoleSelectionScreen(
                onRoleSelected = { role ->
                    navController.navigate(role)
                },
                onLogout = {
                    FirebaseAuth.getInstance().signOut()

                    navController.navigate("login") {
                        popUpTo("role_selection") {
                            inclusive = true
                        }
                    }
                }
            )
        }

        // Other accounts wait for backend role verification
        composable("awaiting_role") {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(24.dp)
            ) {
                Text("Authentication successful")

                Text(
                    "Your institution account and role must be verified."
                )

                Button(
                    onClick = {
                        FirebaseAuth.getInstance().signOut()

                        navController.navigate("login") {
                            popUpTo("awaiting_role") {
                                inclusive = true
                            }
                        }
                    }
                ) {
                    Text("Sign out")
                }
            }
        }

        // Dashboards
        composable("student") {
            StudentDashboard()
        }

        composable("teacher") {
            TeacherDashboard()
        }

        composable("admin") {
            AdminDashboard()
        }
    }
}
