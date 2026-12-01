package com.zerotrust.attendance.data

import com.zerotrust.attendance.BuildConfig
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

data class InstitutionMembership(
    val id: String,
    val institutionId: String,
    val institutionName: String,
    val role: String,
)

data class InstitutionSelection(
    val institutionName: String,
    val role: String,
)

object BackendAuthClient {
    fun getMemberships(idToken: String): List<InstitutionMembership> {
        val response = request("auth/me", idToken)
        val memberships = response.getJSONArray("memberships")
        return (0 until memberships.length()).map { index ->
            val membership = memberships.getJSONObject(index)
            InstitutionMembership(
                id = membership.getString("id"),
                institutionId = membership.getString("institution_id"),
                institutionName = membership.getString("institution_name"),
                role = membership.getString("role"),
            )
        }
    }

    fun selectInstitution(idToken: String, membershipId: String): InstitutionSelection {
        val body = JSONObject().put("membership_id", membershipId)
        val response = request("auth/institution", idToken, "POST", body)
        return InstitutionSelection(
            institutionName = response.getJSONObject("institution").getString("name"),
            role = response.getJSONObject("membership").getString("role"),
        )
    }

    private fun request(
        path: String,
        idToken: String,
        method: String = "GET",
        body: JSONObject? = null,
    ): JSONObject {
        val baseUrl = BuildConfig.BACKEND_BASE_URL.trimEnd('/')
        val connection = URL("$baseUrl/$path").openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method
            connection.connectTimeout = 10_000
            connection.readTimeout = 10_000
            connection.setRequestProperty("Authorization", "Bearer $idToken")
            connection.setRequestProperty("Accept", "application/json")
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { output ->
                    output.write(body.toString().toByteArray(Charsets.UTF_8))
                }
            }

            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val responseText = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            val response = if (responseText.isBlank()) JSONObject() else JSONObject(responseText)
            if (status !in 200..299) {
                val message = response.optString("message")
                    .ifBlank { response.optString("error") }
                    .ifBlank { "Backend request failed (HTTP $status)." }
                throw IllegalStateException(message)
            }
            return response
        } finally {
            connection.disconnect()
        }
    }
}
