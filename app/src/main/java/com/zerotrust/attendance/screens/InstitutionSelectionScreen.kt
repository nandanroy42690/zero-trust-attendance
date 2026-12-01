package com.zerotrust.attendance.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.zerotrust.attendance.data.InstitutionMembership

@Composable
fun InstitutionSelectionScreen(
    memberships: List<InstitutionMembership>,
    isLoading: Boolean,
    errorMessage: String?,
    onSelect: (InstitutionMembership) -> Unit,
    onSignOut: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        verticalArrangement = Arrangement.Center,
    ) {
        Text("Choose your institution", style = MaterialTheme.typography.headlineSmall)
        Spacer(Modifier.height(16.dp))

        memberships.forEach { membership ->
            Card(modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp)) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(membership.institutionName, style = MaterialTheme.typography.titleMedium)
                    Text(membership.role.lowercase().replaceFirstChar { it.uppercase() })
                    Spacer(Modifier.height(8.dp))
                    Button(
                        onClick = { onSelect(membership) },
                        enabled = !isLoading,
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text("Continue")
                    }
                }
            }
        }

        if (isLoading) {
            Spacer(Modifier.height(12.dp))
            CircularProgressIndicator()
        }
        if (!errorMessage.isNullOrBlank()) {
            Spacer(Modifier.height(12.dp))
            Text(errorMessage, color = MaterialTheme.colorScheme.error)
        }
        Spacer(Modifier.height(12.dp))
        Button(onClick = onSignOut, enabled = !isLoading) { Text("Sign out") }
    }
}
