using System.Net;
using System.Text.Json;

namespace ILearn.Application.Reviewing;

public static class AiErrorMessages
{
    public static string DescribeNetworkError(Exception ex) => ex switch
    {
        HttpRequestException { StatusCode: HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden } =>
            "احراز هویت ناموفق بود (۴۰۱/۴۰۳)؛ کلید API یا دسترسی مدل را بررسی کن.",
        HttpRequestException { StatusCode: HttpStatusCode.NotFound } =>
            "Endpoint یا نام مدل پیدا نشد (۴۰۴)؛ آدرس و نام دقیق مدل را بررسی کن.",
        HttpRequestException { StatusCode: HttpStatusCode.PaymentRequired } =>
            "اعتبار حساب برای این مدل کافی نیست یا مدل پولی است (۴۰۲).",
        HttpRequestException { StatusCode: HttpStatusCode.TooManyRequests } =>
            "محدودیت نرخ درخواست سرویس هوش مصنوعی (۴۲۹)؛ کمی صبر کن یا از خودارزیابی آفلاین Rubric استفاده کن.",
        HttpRequestException httpEx =>
            $"ارتباط با سرویس هوش مصنوعی برقرار نشد{(httpEx.StatusCode is { } s ? $" (کد {(int)s})" : "")}. آدرس Endpoint و در دسترس بودن سرویس را بررسی کن.",
        TaskCanceledException =>
            "مهلت انتظار پاسخ تمام شد. اگر از مدل محلی سنگین یا Reasoning بالا استفاده می‌کنی، لحظاتی بعد دوباره امتحان کن.",
        ArgumentException or InvalidOperationException or InvalidDataException => ex.Message,
        JsonException => "پاسخ دریافتی از سرویس هوش مصنوعی قالب JSON معتبر نداشت.",
        _ => "ارتباط با سرویس هوش مصنوعی با خطا روبه‌رو شد؛ می‌توانی از ارزیابی آفلاین Rubric استفاده کنی."
    };
}
