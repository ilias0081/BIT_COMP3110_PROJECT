static int count_eligible_scores(const int scores[], int size, int minimum_score)
{
    if (size <= 0)
        return 0;
    int right = size;
    int left = 0;
    while (left < right)
    {
        const int mid = left + (right - left) / 2;
        if (scores[mid] < minimum_score)
            left = mid + 1;
        else
            right = mid;
    }
    return size
        - left;
}
