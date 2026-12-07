static int count_eligible_scores(const int scores[], int size, int minimum_score)
{
    // Binary search for first eligible score
    int left = 0;
    int right = size - 1;
    while (left <= right)
    {
        int mid = left + (right - left) / 2;
        if (scores[mid] < minimum_score)
            left = mid + 1;
        else
            right = mid - 1;
    }
    return size - left;
}
