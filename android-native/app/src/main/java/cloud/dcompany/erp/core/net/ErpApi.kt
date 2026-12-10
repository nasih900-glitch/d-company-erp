package cloud.dcompany.erp.core.net

import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.HeaderMap
import retrofit2.http.HTTP
import retrofit2.http.PATCH
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query

/**
 * Every money-mutating call takes an Idempotency-Key. The backend stores the
 * response against that key, so a retry after a dropped connection replays the
 * original result instead of charging a second time. The key must therefore be
 * generated once per logical attempt and reused across retries — never
 * regenerated inside a retry loop.
 */
interface ErpApi {

    @GET("public/client-compatibility")
    suspend fun clientCompatibility(
        @Query("platform") platform: String,
        @Query("version_code") versionCode: Int,
    ): ClientCompatibilityResponse

    @POST("auth/login")
    suspend fun login(@Body body: LoginRequest): TokenPair

    @POST("auth/refresh")
    suspend fun refresh(@Body body: RefreshRequest): TokenPair

    /** Best-effort server revocation; local sign-out never waits indefinitely for it. */
    @POST("auth/logout")
    suspend fun logout(): AccountActionResponse

    @POST("auth/password-reset/request")
    suspend fun requestPasswordReset(@Body body: PasswordResetRequest): PasswordResetChallenge

    @POST("auth/password-reset/confirm")
    suspend fun confirmPasswordReset(
        @Body body: PasswordResetConfirmRequest,
    ): AccountActionResponse

    @GET("auth/me")
    suspend fun me(): MeResponse

    @GET("menu/items")
    suspend fun menuItems(@Query("category_id") categoryId: String? = null): List<MenuItem>

    @GET("menu/categories")
    suspend fun menuCategories(): List<MenuCategory>

    @GET("pos/orders/{id}")
    suspend fun order(@Path("id") id: String): Order

    @GET("customers/by-phone/{phone}/rewards")
    suspend fun customerRewards(
        @Path("phone") phone: String,
    ): List<CustomerRewardEligibility>

    @GET("pos/receipts")
    suspend fun receiptHistory(
        @Query("cursor") cursor: String? = null,
        @Query("limit") limit: Int = 50,
        @Query("q") query: String? = null,
        @Query("date_from") dateFrom: String? = null,
        @Query("date_to") dateTo: String? = null,
        @Query("station_id") stationId: String? = null,
        @Query("amount_minor") amountMinor: Long? = null,
        @Query("method") method: String? = null,
        @Query("staff_user_id") staffUserId: String? = null,
    ): CanonicalReceiptPage

    @GET("pos/receipts/{order_id}")
    suspend fun receipt(@Path("order_id") orderId: String): CanonicalReceipt

    @GET("pos/receipts/{order_id}/investigation")
    suspend fun investigateReceipt(@Path("order_id") orderId: String): ReceiptInvestigation

    @POST("pos/receipts/{order_id}/mistake-reports")
    suspend fun reportReceiptMistake(
        @Path("order_id") orderId: String,
        @Header("Idempotency-Key") idempotencyKey: String,
        @Body body: ReceiptMistakeRequest,
    ): ReceiptMistakeAcknowledgement

    @GET("pos/receipt-mistake-reports")
    suspend fun receiptMistakeReports(@Query("before") before: String? = null): ReceiptMistakeReportPage

    /** Retrofit repeats `status` once per list entry — matches the backend's `list[str]` param. */
    @GET("pos/orders")
    suspend fun orders(
        @Query("status") status: List<String>,
        @Query("limit") limit: Int = 500,
    ): List<OrderListItem>

    @GET("pos/orders?status=held")
    suspend fun heldOrderPage(
        @Query("limit") limit: Int,
        @Query("held_cursor") cursor: String?,
    ): retrofit2.Response<List<OrderListItem>>

    @POST("pos/orders")
    suspend fun createOrder(
        @Body body: CreateOrderRequest,
        @Header("Idempotency-Key") idempotencyKey: String,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): Order

    @PATCH("pos/orders/{id}/customer")
    suspend fun updateOrderCustomer(
        @Path("id") id: String,
        @Body body: OrderCustomerUpdateRequest,
        @Header("Idempotency-Key") idempotencyKey: String,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): Order

    @PATCH("pos/orders/{id}/discount")
    suspend fun updateOrderDiscount(
        @Path("id") id: String,
        @Body body: OrderDiscountUpdateRequest,
        @Header("Idempotency-Key") idempotencyKey: String,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): Order

    @PATCH("pos/orders/{id}/points")
    suspend fun updateOrderPoints(
        @Path("id") id: String,
        @Body body: OrderPointsRedemptionUpdateRequest,
        @Header("Idempotency-Key") idempotencyKey: String,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): Order

    @PATCH("pos/orders/{id}/reward")
    suspend fun updateOrderReward(
        @Path("id") id: String,
        @Body body: cloud.dcompany.erp.core.net.OrderRewardRedemptionUpdateRequest,
        @Header("Idempotency-Key") idempotencyKey: String,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): Order

    /**
     * Atomically moves a private direct cart from `open` to `held` and leases
     * that exact immutable bill to this installed client. The same body,
     * idempotency key and installation identity must be replayed after an
     * interrupted response.
     */
    @POST("pos/orders/{id}/publish-checkout-claim")
    suspend fun publishDirectCheckoutClaim(
        @Path("id") id: String,
        @Body body: PublishDirectCheckoutClaimRequest,
        @Header("Idempotency-Key") idempotencyKey: String,
        @Header("X-Checkout-Client-Instance") checkoutClientInstance: String,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): CheckoutClaimResult

    @GET("pos/orders/{id}/retained-mistake-review")
    suspend fun reviewRetainedMistake(
        @Path("id") id: String,
        @Header("X-Checkout-Claim") checkoutClaimToken: String,
    ): RetainedMistakeReview

    @POST("pos/orders/{id}/retained-mistake-correction")
    suspend fun correctRetainedMistake(
        @Path("id") id: String,
        @Body body: RetainedMistakeCorrectionRequest,
        @Header("X-Checkout-Claim") checkoutClaimToken: String,
        @Header("Idempotency-Key") idempotencyKey: String,
    ): RetainedMistakeCorrectionResult

    @HTTP(method = "DELETE", path = "pos/orders/{id}", hasBody = true)
    suspend fun voidOrder(
        @Path("id") id: String,
        @Body body: VoidOrderRequest,
        @Header("X-Checkout-Claim") checkoutClaimToken: String? = null,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    )

    @POST("pos/orders/{id}/checkout-claim")
    suspend fun acquireCheckoutClaim(
        @Path("id") id: String,
        @Header("X-Checkout-Client-Instance") checkoutClientInstance: String,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): CheckoutClaimResult

    @DELETE("pos/orders/{id}/checkout-claim")
    suspend fun releaseCheckoutClaim(
        @Path("id") id: String,
        @Header("X-Checkout-Claim") checkoutClaimToken: String,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    )

    @POST("pos/orders/{id}/payments")
    suspend fun recordPayment(
        @Path("id") id: String,
        @Body body: PaymentRequest,
        @Header("Idempotency-Key") idempotencyKey: String,
        @Header("X-Checkout-Claim") checkoutClaimToken: String? = null,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): PaymentResult

    /** Every leg and invoice finalization commits in one backend transaction. */
    @POST("pos/orders/{id}/payment-bundle")
    suspend fun recordPaymentBundle(
        @Path("id") id: String,
        @Body body: PaymentBundleRequest,
        @Header("Idempotency-Key") idempotencyKey: String,
        @Header("X-Checkout-Claim") checkoutClaimToken: String? = null,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): PaymentBundleResult

    @POST("pos/orders/{id}/finalize-zero")
    suspend fun finalizeZeroTotalOrder(
        @Path("id") id: String,
        @Header("Idempotency-Key") idempotencyKey: String,
        @Header("X-Checkout-Claim") checkoutClaimToken: String?,
        @HeaderMap provenance: Map<String, String> = emptyMap(),
    ): ZeroTotalFinalizationResult

    @GET("settings/terminals")
    suspend fun terminals(@Query("branch_id") branchId: String? = null): List<Terminal>
}
