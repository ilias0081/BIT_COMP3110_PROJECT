#include <string>
#include <vector>

using std::string;
using std::vector;

int price_sampler_order(int item_price_cents, const vector<string>& varieties)
{
    const int price_percent[] = {100, 95, 85, 70};
    vector<string> labels;
    vector<int> quantities;

    for (const string& variety : varieties)
    {
        bool found = false;
        for (std::size_t i = 0; i < labels.size(); i++)
        {
            if (labels[i] == variety)
            {
                quantities[i]++;
                found = true;
                break;
            }
        }
        if (!found)
        {
            labels.push_back(variety);
            quantities.push_back(1);
        }
    }

    auto remaining = varieties.size();
    long long weighted_items = 0;

    while (remaining > 0)
    {
        int pack_size = 0;
        for (std::size_t i = 0; i < quantities.size() && pack_size < 4; i++)
        {
            if (quantities[i] > 0)
            {
                quantities[i]--;
                remaining--;
                pack_size++;
            }
        }
        weighted_items += pack_size * price_percent[pack_size - 1];
    }
    long long total_cents = item_price_cents * weighted_items / 100;
    return static_cast<int>(total_cents);
}
